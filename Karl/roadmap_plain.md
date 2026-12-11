# Solar Sentinel project roadmap – plain version

*Forecasting geomagnetic storms one hour ahead*

Based on `Nooshin/Solar_Sentinel_Project_Roadmap.pdf`. Same content, simpler sentences, a few extra explanations.
Covered so far: page 1, complete.

---

## Where we are

We have finished reviewing the data. Now we face one main question.

Some solar wind measurements are missing. We could estimate them and fill the gaps. But filling gaps takes extra work. It means more code, more computing time and more things that can go wrong. So it is only worth it if the storm warnings get clearly better.

We will answer this question in two steps.

**Step 1: Build an observation-only dataset.**
This table contains only real measurements. If a minute is missing, the cell stays empty. Nothing is estimated or filled in. This table is our baseline. Every other method is compared against it.

| Minute | Real measurement | Observation-only | With gap filling |
|---|---|---|---|
| 08:00 | −3.1 | −3.1 | −3.1 |
| 08:01 | missing | *empty* | −3.3 (estimated) |
| 08:02 | −3.5 | −3.5 | −3.5 |

**Step 2: Compare cleaning methods and magnetic features.**

- **Cleaning methods** are ways to handle gaps. We can leave the gap empty. We can repeat the last value for a few minutes (forward fill). We can draw a line between the values before and after the gap (interpolation). Or we can let a machine learning model estimate the missing values (SAITS, BRITS or CDTI).
- **Magnetic features** are numbers we calculate from the magnetic field (Bz) over the last three hours. How strongly does the field point south? How long has it pointed south without a break? Is it getting stronger right now?

We always change only one thing at a time. The forecast times, the test years and the model stay the same. This way we know where an improvement comes from.

### The three gap-filling models

| Model | How it works | Our view |
|---|---|---|
| **BRITS** (2018) | A recurrent network. It reads the data forwards and backwards, one step at a time. | Well tested, but slow. |
| **SAITS** (2022) | A self-attention network, similar to a transformer. It looks at all minutes at once. | Faster, and in its paper usually more accurate than BRITS. |
| **CDTI** (2026) | A very new method. Probably a diffusion model (not yet checked). | Likely expensive to run. The roadmap only plans it if time and computing power allow. |

We can rule out a lot before running anything:

- **Short gaps** of 1 to 4 minutes make up almost 88% of all interruptions. Simple forward fill or interpolation is enough here.
- **Long gaps** of three hours or more cannot be filled in a trustworthy way. They stay empty.
- **Only the medium gaps** in between are interesting. The gap inventory will show how often they happen.
- **One trap:** all three models also use values from *after* a gap. At forecast time, those values do not exist yet. So we may only give the models data up to the moment of the forecast. Otherwise they would use knowledge of the future.

Suggestion: test SAITS at most. Skip BRITS and CDTI.

---

## What exactly we forecast

**The Kp index** measures how disturbed Earth's magnetic field is. It runs from 0 to 9.

**Kp comes in three-hour blocks.** There is no Kp value for every minute. There is one value for each fixed three-hour block. A day has eight blocks: 00–03, 03–06, 06–09, 09–12, and so on. All times are in UTC, the world time standard without time zones or daylight saving. These block limits are official and the same worldwide.

**The forecast rule:** At the forecast time t, we look one hour ahead. We find the block that contains t + 1 hour. We predict Kp for that block.

- At 08:00, one hour ahead is 09:00. So we forecast the block 09:00–12:00.
- At 10:30, one hour ahead is 11:30. That is also the block 09:00–12:00, but this block has already started.

For the tests on past data, we used one forecast per block. It was made exactly one hour before the block started.

**Storm block:** a block with a measured Kp of 5 or higher.

**Storm onset:** the first storm block after a quiet block.

| Block | Kp | |
|---|---|---|
| 06–09 | 3 | quiet |
| 09–12 | 4 | quiet, value present |
| **12–15** | **6** | **storm onset** |
| 15–18 | 7 | storm continues, not an onset |
| 18–21 | 3 | quiet |

**Validated below-threshold block:** the quiet block before the onset must have a real Kp value below 5. If that value is missing, we cannot be sure. The storm might have started earlier. In that case the block does not count as an onset.

**Why onsets matter:** Forecasting a storm that is already running is easy. You just repeat the last Kp value. The hard part is to see a storm coming while everything is still quiet. At that point only the solar wind gives a hint. This is what our model is built for.

---

## What the data review found

### Archive and labels

> 24,193,440 minute timestamps checked. Excluded 59,040 empty future rows. Of 134,040 validated Kp blocks, 5,457 (4.07%) reached storm level.

The archive has one row per minute. We checked about 24 million of them. That is roughly 46 years of data.

59,040 rows were empty because they lie in the future. The file already has rows for dates that have not happened yet. We removed them.

Kp values are our **labels**. A label is the answer the model should learn to predict. We have 134,040 three-hour blocks with a valid Kp value. Only 5,457 of them are storm blocks. That is about 4 in 100.

**Why this matters:** storms are rare. A model that always says "no storm" would be right 96% of the time. It would still be useless. So we cannot judge a model by its overall accuracy alone. We must check how many storms it actually catches.

### Coverage

> Short gaps of 1–4 minutes made up 87.77% of interruptions. Gaps of at least three hours accounted for 57.58% of missing minutes.

Coverage means: how much of the time do we actually have data?

This finding looks like a contradiction at first, but it is not. There are two ways to count gaps:

- **By number of gaps:** most gaps are tiny. Almost 88 of every 100 gaps last only 1 to 4 minutes.
- **By missing minutes:** a few long gaps eat up most of the missing time. Gaps of three hours or more cause about 58% of all missing minutes.

Example: ten gaps of 2 minutes each lose 20 minutes. One gap of 3 hours loses 180 minutes.

**Why this matters:** short gaps are easy to fill with simple methods. Long gaps cannot be filled in a trustworthy way. A three-hour gap covers the whole input window of one forecast.

### Forecast opportunities

> In 1995–2025, 815 of 1,198 confirmed onsets met both input rules: at least 144 of 180 minutes observed jointly and a joint observation in the final five minutes.

Between 1995 and 2025 there were 1,198 confirmed storm onsets. For each one, we asked: would we have had enough data to make a forecast?

Each forecast looks at the last 180 minutes (three hours) of solar wind data. We set two rules:

1. **Enough data:** at least 144 of the 180 minutes must be **jointly observed**. That means the magnetic field and the plasma (wind speed and density) were all measured in the same minute. 144 of 180 is 80%.
2. **Fresh data:** at least one jointly observed minute must fall in the last five minutes before the forecast. Old data alone is not good enough.

815 onsets passed both rules. That is about two out of three. For the other third, we would not have had enough good data in real time.

### Matched analysis

> Each eligible onset had one reference matched by issue year, month and UTC hour. Duration, persistence, southward strength, wind-speed weighting and dynamic pressure were compared on shared observed minutes.

We wanted to know: what does the solar wind look like just before a storm starts? To see this, we need a fair comparison case.

So each of the 815 onsets got one **reference**. The reference is a forecast time without a storm onset (presumably a quiet one). It comes from the same year, the same month and the same hour of the day (UTC). This keeps things like the solar cycle, the season and the time of day equal. Only the storm makes the difference.

We then compared the two cases on these properties:

- **Duration:** how long the magnetic field pointed south in total.
- **Persistence:** the longest stretch in which it pointed south without a break.
- **Southward strength:** how strongly it pointed south.
- **Wind-speed weighting:** southward strength multiplied by wind speed. Fast wind with a southward field hits Earth harder.
- **Dynamic pressure:** how hard the solar wind pushes on Earth's magnetic field. It depends on speed and density.

**Shared observed minutes** means we only used minutes that were measured in both cases. If a minute is missing in one case, we skip it in the other case too. This keeps the comparison fair.

### What these results are good for

> The 815 pairs support physical interpretation. Continuous chronological blocks retain the storm frequency needed to evaluate false alarms and operational coverage.

The 815 pairs help us understand the physics: what is different in the solar wind before a storm?

But the pairs are half storm and half no storm. In reality only about 4% of blocks are storms. So the pairs cannot tell us how a model performs in daily use.

For that, we test on **continuous blocks in time order**, just like the model would see them in real life. Only then can we count:

- **False alarms:** how often the model warns, but no storm comes.
- **Operational coverage:** how often the model could make a forecast at all, given the gaps in the data.
