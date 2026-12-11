import React from "react";
import { Composition } from "remotion";
import { Part1 } from "./Part1";
import { Part2 } from "./Part2";
import { Knot } from "./Knot";
import { BzDoor } from "./BzDoor";
import { GroundCurrent } from "./GroundCurrent";
import { History } from "./History";
import { LOOP_FRAMES } from "./common";

const loop = { durationInFrames: LOOP_FRAMES, fps: 15, width: 1920, height: 1080 };

export const Root: React.FC = () => (
  <>
    <Composition id="Part1" component={Part1} durationInFrames={450} fps={30} width={1920} height={1080} />
    <Composition id="Part2" component={Part2} durationInFrames={450} fps={30} width={1920} height={1080} />
    <Composition id="Knot" component={Knot} {...loop} />
    <Composition id="BzDoor" component={BzDoor} {...loop} />
    <Composition id="GroundCurrent" component={GroundCurrent} {...loop} />
    <Composition id="History" component={History} {...loop} />
  </>
);
