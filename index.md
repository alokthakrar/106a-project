---
layout: default
title: TurtleBowl
---

<a id="demo"></a>

## TurtleBowl: bowling with a printed bat

*Tiger Zhang, Namwook Lee, Divit Chopra, Alok Thakrar. EECS C106A / 206A, Fall 2026.*

Our project is a TurtleBot3 Burger that finds a ball and a rack of ten pins on a carpeted floor, drives to the right spot beside the ball, and hits it with a bat bolted to the side of the robot. The robot has no arm and no new actuator. It swings the bat by turning in place, so the same two wheel motors that drive it also deliver the strike. The ball is a blue 2.8 in wiffle ball and the pins are 3D printed, red, and about two thirds of full size.

On hardware the robot located the ball, staged itself, struck the ball with the bat and knocked pins over. We did not log enough runs to quote a hit rate for the hardware, so the quantitative results on this page come from our MuJoCo simulation, and we say which is which wherever it matters.

<figure>
  <video controls preload="metadata" poster="{{ '/assets/img/frame_strip.jpg' | relative_url }}" width="100%">
    <source src="{{ '/assets/video/sim_bat_frame.mp4' | relative_url }}" type="video/mp4">
  </video>
  <figcaption><b>Video 1.</b> One frame of two balls in simulation, overview on the left and the robot's webcam with detections on the right. The simulator runs the same perception and planning code as the robot.</figcaption>
</figure>

{% if site.real_video %}
<figure>
  <div class="videoframe"><iframe src="{{ site.real_video }}" allowfullscreen></iframe></div>
  <figcaption><b>Video 2.</b> The robot on hardware.</figcaption>
</figure>
{% endif %}

## Introduction

Bowling is a useful problem for a mobile base because the task is simple to state and unforgiving to execute. A pin is a few centimetres wide, the ball has to arrive within a few centimetres of where the robot aimed it, and the robot gets no second look once the ball has left the bat. The task also touches each of the things the course asks for. Sensing is a low-mounted webcam and a LiDAR. Planning is where to stand, which pin to aim for and how to get there without disturbing the rack. Actuation is a swing that has to launch a 25 g ball at a repeatable speed and direction using only a differential drive.

We took the lab's TurtleBot3 Burger as given and treated everything else as design. The robot's top speed is 0.22 m/s, so the first question was how a machine that slow could send a ball across a lane at all. A ball pushed at 0.2 m/s stops within a few centimetres on carpet. The answer we settled on is to use the angular speed of the base instead of its forward speed. A bat that reaches 0.35 m from the wheel axle moves at about 0.9 m/s at its tip when the robot spins at 2.6 rad/s, more than four times the driving speed.

## Three key challenges

Most of the work went into three problems, and each changed the design more than we expected.

**Choosing the implement.** We compared several ways of getting a ball moving, from a flat bumper to a servo pendulum, before committing to a printed bat. The choice depended on speed, on what the robot could carry without electrical modification, and on what we could print and keep aligned. [Details in the design section](#choosing-the-implement).

**Perception, and the gap between simulation and the room.** Classical colour-based detection worked in the simulator and failed in the lab for reasons that were mostly ours: a camera calibration that was less certain than it looked, a size parameter typed in a few percent wrong, and lighting that moved the colours we were keying on. We traced these with a controlled study on the simulator's frames. [Details in the perception section](#perception).

**Calibrating the swing.** The bat does not launch the ball in a straight line along the face normal. The ball is dragged around with the bat for the first 17 to 20 cm, so the direction depends on where on the bat it is struck, and the spin speed we assumed turned out to be faster than the robot's motors would follow. [Details in the control section](#control).

## Design

The full system is a pipeline from the webcam to the wheels (Figure 1). Perception turns images into positions of the ball and the pins. Planning picks a pin to aim at, finds a stance for the robot such that the throw passes through that pin, and plans a path to the stance that keeps the bat clear of everything else. Control executes the path, runs in toward the ball and swings, and a thin safety layer sits between the controller and the motors.

<figure>
  <img src="{{ '/assets/img/system_design.png' | relative_url }}" alt="System overview">
  <figcaption><b>Figure 1.</b> System overview. Webcam frames go to perception (P), which produces a scene estimate. The planner (S) chooses a stance and aim from that estimate and a launch table tuned in the simulator, and its command passes through a safety gate to the robot. Odometry and LiDAR feed back into the planner. The renders are from the simulator's model of the actual robot.</figcaption>
</figure>

The robot runs ROS 2. Two processes matter. On the robot, the stock TurtleBot3 bringup publishes odometry, the LiDAR scan and wheel commands, and a USB camera node publishes images. On a workstation on the same network we run perception, the bowling state machine and the safety node. Splitting the work this way kept the robot's computer free, at the price of sending raw 640 by 480 images over Wi-Fi at roughly 7 Hz.

### Choosing the implement

The first stage of the project was a MuJoCo feasibility study that asked which add-on would give the ball enough speed and a repeatable direction. We simulated a flat bumper that rams the ball, a rotating bat on the robot's side, and a servo-driven pendulum, each with 100 randomised trials (start pose, latency, friction and motor parameters). Table 1 gives the representative results.

| Implement | Ball speed (m/s) | Pins down (mean) | Lane |
|---|---|---|---|
| Ram with a bumper | 0.21 | 1.0 | 1 m |
| Rotating bat, 25 cm | 0.47 | 2.4 | 1 m |
| Rotating bat, 35 cm | 0.48 | 2.7 | 1 m |
| Servo pendulum, 15 cm arm | 0.96 | 5.6 | 2 m |

*Table 1. Early feasibility study in simulation (100 randomised trials per row; the pendulum was run on a longer lane). The later, more detailed robot model measured ball speeds near 0.9 m/s for the bat when the ball was struck close to the tip.*

Ramming was ruled out quickly. The robot cannot exceed 0.22 m/s, so the ball leaves at about that speed, rolls a short distance on carpet and topples at most the head pin. We tried the same idea with a U-shaped funnel that carries the ball against the robot's front, and with the funnel moved to a carriage beside the left wheel so that the camera's view stayed clear. In the full pipeline simulation, the front U averaged 2.6 pins per frame (a frame is two balls) and the side carriage 3.8, against 9.2 for the bat (Figure 2). Both U variants are limited by the same thing: the ball is released at the robot's driving speed.

<figure>
  <img src="{{ '/assets/img/mounts_closeup.jpg' | relative_url }}" alt="Two robots in simulation, one with a side U and one with the bat">
  <figcaption><b>Figure 2.</b> The side-carriage U (left of the robot) and the bat (right), as modelled in the simulator. In the same pipeline the bat averaged 9.2 ± 0.2 pins per frame against 3.8 ± 0.6 for this U and 2.6 ± 0.6 for a U at the front. The U runs used a billiard ball and the bat a hockey ball, so the comparison is indicative rather than controlled.</figcaption>
</figure>

The servo pendulum scored highest in the feasibility study, and it deserves a fair account. It would have been the best-performing option if we could have added an actuator and a power path to the robot. The course allows no modification to a robot without approval from the lab staff, which counted against the pendulum. The bat does not need one: it clamps to two screw holes that already exist on the robot's third plate, and the wheels are the actuator. That also made the bat the cheapest design to iterate, because a failed print costs an afternoon rather than a rewiring.

The bat as built is 35 cm from the wheel axle to its tip, 20 mm thick and 40 mm tall, with the blade running 12 to 52 mm above the floor so that it meets the ball near its equator. It prints as two parts, a clamp with an arch over the wheel and an outer blade, joined by a 45 mm lap joint held with two M3 bolts, because a 35 cm bat does not fit on a desktop printer bed. Together they weigh about 146 g in PLA. The clamp uses two M3 screws through the lug holes in the plate edge. We wrote the CAD as a parametric script and checked it automatically against the robot's mesh for clearances to the wheel, the standoffs and the plates, and for printability without supports.

<div class="two-up">
<figure>
  <img src="{{ '/assets/img/cad_bat_hero.png' | relative_url }}" alt="Bat on the robot, rendered">
  <figcaption><b>Figure 3a.</b> The printed bat on the robot's mesh.</figcaption>
</figure>
<figure>
  <img src="{{ '/assets/img/cad_bat_clamp.png' | relative_url }}" alt="Bat clamp detail">
  <figcaption><b>Figure 3b.</b> The clamp: two jaws grip the plate edge, one screw through each lug.</figcaption>
</figure>
</div>

The pins went through a similar iteration. A pin that is light and tall falls over easily, which is what we want, but a top-heavy printed pin falls more reliably still. In open-loop simulated swings from 0.5 m, the top-heavy printed pin lost 7.6 of 10 per swing, the same pin with its weight at the base 2.6, and a 15 cm toy pin 4.3. We printed pins at about 68 % of the original CAD, with a thin shell and a solid red cap, and for the hardware runs we used the body only: 56 mm tall with a 10 mm rim radius, set 52 mm apart in a ten-pin triangle.

## Hardware

| Part | What we used |
|---|---|
| Base | TurtleBot3 Burger: two Dynamixel XL430 wheel motors, OpenCR controller, LDS-01 LiDAR 18 cm above the floor |
| Camera | USB webcam, 640 × 480, mounted about 9 cm ahead of the wheel axle and 6 cm above the floor, tilted up roughly 8 to 13° |
| Implement | Printed 35 cm bat in PLA, clamped to the right side of the third plate |
| Ball | 2.8 in (71 mm) blue wiffle ball, roughly 25 to 30 g |
| Pins | Ten printed red pins at about 68 % scale, 52 mm apart |
| Compute | Raspberry Pi on the robot; workstation for perception, planning and control |

The LiDAR sits above the ball and the pins, so it sees walls and people but not the targets. It is used only for keeping the planned stance clear of obstacles and as a front guard in the safety node. The camera is mounted low on purpose, which gives a clean side view of the pins but leaves them only about 25 to 40 pixels tall at 1 to 1.5 m.

## Perception

Perception is classical computer vision, written for a low camera and a known set of objects. The camera is too close to the floor for floor-plane ranging to be usable: with the lens about 5 cm up, a 1° tilt error moves a range estimate at 1 m by tens of centimetres. We therefore range both targets from their known sizes, which makes the estimates depend on a measured radius or height rather than on the camera's pose.

**The ball** is found by thresholding in HSV and fitting the blob's outline. Given the ball's radius R and the angular radius α its outline subtends, the distance from the camera is D = R / sin α. A sphere away from the optical axis images as an ellipse, and at 16° off axis a simple circle fit reads about 6 % short, so we fit the projection cone instead of a circle. Two colour ranges are used, one for the saturated blue and one for the pale blue that the top of the ball turns under ceiling lights.

**The pins** are red, so they are found with a red threshold, and each one is ranged from the elevation angles of its top and its foot in the image: ρ = H / (tan e<sub>top</sub> − tan e<sub>foot</sub>), where H is the pin height. A pitch error shifts both angles by the same amount and leaves ρ almost unchanged, which is the reason for choosing this form. A detection is rejected if its foot would not be on the floor at the range the height implies, which removes red objects on chairs and bags. Pins in a rack stand in front of one another, so only some of them are visible from any one position. A rack fit then lays the ten-pin triangle over the visible pins, by RANSAC, and fills in the ones that are hidden.

<figure>
  <img src="{{ '/assets/img/system_design_detail.png' | relative_url }}" alt="Perception and planning in more detail">
  <figcaption><b>Figure 4.</b> Perception (top) and planning (bottom) in more detail. The pin step shows the vertical top-to-foot line used for ranging; the aim step shows the throw leaving perpendicular to the bat.</figcaption>
</figure>

### Debugging perception and the sim-to-real gap

Detection worked well in the simulator and then failed in the lab, and it took us longer than anything else to understand why. Our first hardware sessions turned up a list of separate problems. A blue shirt in the room matched the ball threshold. Ceiling lights washed out the top of the ball so that its apparent radius shrank and its range read about 6 % too far. The camera's default intrinsics were a placeholder (a focal length of 700 pixels), so we loaded the calibration from Lab 6 instead, and an audit of our simulator in late November showed that calibration was poorly conditioned: refitting the same images moved the principal point from (271, 203) to (337, 248) while the reprojection error stayed at 0.7 pixels. Floor-based ranging, which we had used in the first simulator, was abandoned for the known-size approach described above. The ball's range read about 4 cm short at 0.5 to 1 m when it was far off the image axis, which is what led to the cone fit.

<div class="two-up">
<figure>
  <img src="{{ '/assets/img/detection_ok.png' | relative_url }}" alt="Detections on a nominal frame">
  <figcaption><b>Figure 5a.</b> The detector on a nominal simulated frame: ball in green, a vertical range line through each pin it found.</figcaption>
</figure>
<figure>
  <img src="{{ '/assets/img/detection_fail.png' | relative_url }}" alt="Same frame after a colour shift, no detections">
  <figcaption><b>Figure 5b.</b> The same view after a white-balance shift of 18 hue units and slightly washed-out colour. Nothing is detected.</figcaption>
</figure>
</div>

The individual fixes were reasonable, but they did not tell us which assumptions the detector was most sensitive to. To find out, we took 24 simulated frames of the final setup, moved one setting at a time away from its true value, and scored the detector against ground truth. A ball counts as found if its position is within 3 cm of the truth, roughly the precision the bat needs. Figure 6 shows the three that mattered most.

<figure>
  <img src="{{ '/assets/img/dr_sensitivity.png' | relative_url }}" alt="Sensitivity of ball and pin detection to colour, ball size and pin size">
  <figcaption><b>Figure 6.</b> One-at-a-time sensitivity of the detector in simulation (24 frames per point; the grey band is nominal). Pin detection falls to zero for a hue shift of six units either way, because the red range is narrow. The ball is found within 3 cm in only 27 to 55 % of frames when its configured radius is 5 % off, since range scales linearly with it. Pin detection halves for a 5 % error in the configured pin height. The study modelled the 65 mm capped pin; the hardware pins are the 56 mm body alone.</figcaption>
</figure>

Two results stand out. The red range we started with was tight enough that a modest white-balance difference between the simulator and the webcam removed every pin. And a few percent of error in a size that we had typed into a configuration file was enough to push the ball out of the precision the swing needs, even though the detector was working perfectly. When we drew all the settings at random together, within the ranges a hand-configured setup might plausibly be off by, the ball was within tolerance in 56 % of draws, the rack fit in 28 %, and both together in 20 %. None of this is a surprise in hindsight, but it moved our attention from the detector's code to its inputs: the measured sizes, the camera model and the colour ranges, which are things we can calibrate on the robot. Pins in a rack hide one another, so only about half of the unhidden pins are found even at nominal settings, and the rack fit is what turns a partial view into a full triangle. In simulation it recovered one in about three quarters of the views from 0.6 to 1.3 m.

## Planning

The planner takes the scene estimate and answers three questions in order: which pin to aim at, where the robot must stand to send the ball there, and how to get to that spot.

**Aim.** The bat is an arm that rotates about the robot's centre, so the ball leaves along the tangent to the circle of radius ρ that passes through the ball, perpendicular to the bat at the moment of contact. That turns aiming into a geometric condition: the robot centre has to sit at distance ρ from the ball on the line perpendicular to the intended throw (Figure 7a). We set ρ to 0.335 m, which means the ball meets the bat about 1.5 cm in from its tip, where the bat is fastest and the contact is least sensitive to small errors in the ball's position. In practice the ball does not leave exactly along the tangent: the bat drags it along the face and it hooks to the left. The simulator gave us the shape of that curve for each contact radius, which we store as a launch table and, in the full planner, use to predict where the ball will be at a given distance. On hardware, the launch was aimed straight along the line from the ball to the target pin with the bat perpendicular to it.

**Choosing the target.** For the first ball, the target is the pin nearest the ball, which is the front of the rack and the most reliably detected. In the full planner each candidate stance is scored by a model of the ball's roll and its collisions with pins, using a constant deceleration of crr·g / (1 + k) for a hollow shell with k = 2/3, and the stance with the most expected pins is kept. The second ball is a spare: the planner searches for the line through the ball that passes through the most standing pins and aims along it.

**Staging.** Because the bat sticks out 35 cm, the planner treats the robot as a disc of that radius whenever it may turn in place, and keeps it outside a keep-out disc around the ball (0.42 m) and around the rack (0.54 m). It plans a path around those discs to the start of a straight run-in, then drives straight at the ball so that the bat arrives broadside and a few centimetres behind it (Figure 7b). The LiDAR contributes obstacles, such as walls and legs, that the stance must also clear.

<figure>
  <img src="{{ '/assets/img/aim_geometry.png' | relative_url }}" alt="Aim geometry and staging path">
  <figcaption><b>Figure 7.</b> (a) The ball leaves along the tangent through its contact point, perpendicular to the bat, so the stance is chosen to put the pins on that line. (b) The planned route goes around the keep-out discs and ends in a straight run-in that brings the bat in broadside.</figcaption>
</figure>

There are two versions of the state machine in the repository. The first is closed-loop. It looks at the ball from close range, predicts the path of the throw, and corrects its stance before swinging, and it re-measures the rack for every ball. This is the version we validated at length in simulation. The second, which is what ran on the robot, looks once. It turns in steps, stopping to take sightings, and freezes a two-dimensional map of the ball and pins from sightings taken while stationary. After that it ignores the camera and executes the plan on odometry: drive around, align, run in, back swing, swing, wait for the ball and pins to settle, then face the rack and count what is left standing. It trades the closed-loop corrections for independence from the camera after the first look, so it depends on perception only at the start of each ball.

## Control

Low-level control is a set of small controllers on top of the robot's velocity interface. Odometry comes from the wheel encoders with yaw from the IMU. Turns are proportional controllers on the accumulated yaw with a minimum rate to overcome static friction, and straight segments hold a heading while driving at 0.08 m/s for the final run-in, which is slow on purpose, because any coasting at the stop moves the bat toward the ball. The swing is open loop: a backswing of 150° clockwise, which moves the bat away from the ball, a pause, then a counter-clockwise spin at the highest rate the motors will follow, continuing 50° past the ball so that the bat is still accelerating through the contact and the ball leaves cleanly. The simulator showed that the backswing angle does not matter (anything from 40° to 240° gave the same launch within 2°), but that follow-through does: with 25° the ball left 13 % slower.

<figure>
  <img src="{{ '/assets/img/swing_sequence.png' | relative_url }}" alt="Three frames of a simulated swing">
  <figcaption><b>Figure 8.</b> A simulated swing on the robot's model: the bat beside the ball, mid-swing, and the ball arriving at the rack with pins falling.</figcaption>
</figure>

Every command passes through a safety node before it reaches the wheels. It clamps the commanded speeds to the robot's limits and scales both linear and angular components together when it has to, so the robot keeps its heading. It sends zero if no command has arrived for 0.5 s, so a stalled workstation cannot leave the robot driving on a stale command. It latches on an e-stop topic. And it removes forward motion when the LiDAR sees something within 15 cm ahead, while still allowing the robot to turn.

### Calibrating the swing

The swing was the part of the system that depended most on numbers we could not get from a datasheet. Our first simulated launch table came from open-loop swings with the robot starting from rest next to a ball. In the complete pipeline, where the robot arrives by driving, the ball went 2.4 cm further left at 0.32 m than that table predicted, because the robot shifts by a few centimetres during the swing in ways its odometry does not see (3.5 cm median error at the swing, 9.8 cm at the 90th percentile). Sixteen practice frames, with the measured path error folded back into the table, brought the mean miss to 0.2 cm. We took the lesson as a procedure for the real robot: measure the throw in the conditions it is used in, not in isolation.

Two limits turned up when we moved to the robot. The motors will not follow the commanded 2.84 rad/s: a probe on the robot showed that its motors follow at most 2.6 rad/s and ignore a command above that, keeping the previous one instead, which is the opposite of saturation. We reduced the swing to 2.6 rad/s, which lowers the tip speed to 0.91 m/s, and added a wheel-speed clamp so that no command is ever above what the motors accept. The second limit concerned ranging. A far look at the ball misjudges its distance by several centimetres, and with a 2 cm gap between bat and ball that was enough for the bat to hit the ball during the run-in. We widened the gap to 10 cm and added a close-range measurement before the swing.

The calibration procedure itself is short. We place the robot with the ball at the strike position, run a practice swing, and measure how far left of the tangent the ball is at 0.2, 0.32, 0.44 and 0.6 m. A single number, an angular trim, shifts the whole curve: a ball passing 4 cm left of the aim point at 1.1 m calls for 2.1° of additional trim. A second number, the carpet's rolling resistance, comes from how far an unobstructed throw rolls. The values committed with the hardware configuration are still the simulator's defaults, which are a trim of 0° and a rolling resistance of 0.05, so we do not report calibrated hardware numbers here.

## Results

**Hardware.** On the robot, the pipeline located the ball, staged to the start of the run-in, ran in, swung, and sent the ball into the rack, knocking pins down. We did not record enough trials to report a success rate or a mean pin count, and we would rather say so than give a figure we cannot support.

**Simulation.** Table 2 summarises the closed-loop planner on 16 randomised frames of two balls each, with printed pins, carpet rolling resistance between 0.03 and 0.065, randomised lighting, a webcam model with lens distortion, noise and JPEG artefacts, Wi-Fi-like delays and odometry from encoders and IMU.

| Condition | Pins per frame (mean ± s.e.) | Ball 1 | All ten down |
|---|---|---|---|
| Hockey ball, as designed | **9.2 ± 0.2** | 7.9 | 9 of 16 frames |
| Floor sloped 0.2° and camera mis-measured by 1.5° and 1 cm | 8.5 ± 0.3 | 6.1 | 4 |
| Launch table off by 3° | 8.3 ± 0.2 | 6.4 | 2 |
| No close look at the ball | 8.6 ± 0.4 | 6.9 | 6 |
| Aim at the nearest pin instead of planning | 8.0 ± 0.4 | 5.4 | 3 |
| Aim at the middle of the pins instead of planning | 8.1 ± 0.4 | 5.8 | 4 |
| Billiard ball (168 g) instead of the hockey ball | 7.8 ± 0.4 | 6.2 | 3 |

*Table 2. Closed-loop bat planner in simulation. The median distance between the ball's path and the aim point was 1.6 cm. The bat never touched a standing pin in any of the 112 frames across all conditions, and in the as-designed condition two of 30 balls were refused because no stance kept the bat clear.*

Two observations from the table. Removing the planner's physics model and aiming at the nearest pin cost about one pin per frame, nearly all of it on the first ball (7.9 against 5.4), so the model earns its complexity mainly when there is a full rack to choose from. And the launch table matters: three degrees of error costs about a pin per frame, which is comparable to the effect of aiming strategy. The results are for a hockey ball and full-size pins, since that is what the tuning was done on; the final ball is lighter and larger and the pins smaller, and the corresponding simulation runs for those were limited to detection and the launch table, not a full 16-frame study. The simulator's pin dynamics are also optimistic: counts jumped with a centimetre of offset, so we trust the comparisons between rows more than the absolute totals.

**Perception in simulation.** For the final setup (all-red pins at 68 % scale, wiffle ball) the detector found the ball within 3 cm in every nominal frame, and found about half of the pins that were not hidden behind others, with a median range error of about 1 cm. The rack fit succeeded in 75 % of nominal views. Figure 6 and the random-draw results above show how quickly those numbers fall when the configuration is wrong.

## Conclusion

The robot does what we set out to do on hardware: it finds a ball and a rack, goes to the right place and hits the ball into the pins with a bat driven by the wheels alone. We ended up with a good deal less than the system we simulated. The version on the robot looks once, trusts odometry afterwards, and aims at the nearest pin, because those choices removed the dependence on the camera at the moments where it was least reliable. The closed-loop planner remains the one we understand best, and it would be the starting point if we continued.

The three challenges taught different lessons. The implement decision showed that a feasibility study in simulation answers questions about speed and direction, but the constraints that actually decided the design were the ones outside it: what we were allowed to modify, what we could print and what the existing hardware could deliver. The perception work made us treat every typed-in number as a measurement that needs a tolerance, and it is the reason that most of the sensitivity study is about configuration rather than code. The swing taught us that calibrating in the conditions of use matters more than calibrating carefully in clean ones.

Several things remain undone. The hardware launch table and rolling resistance still need calibrating on the carpet, and a systematic hit-rate measurement with enough runs to quote an interval would be the next piece of evidence. The camera calibration should be redone with the checkerboard held across the whole image, especially its lower third, where the ball and pin feet appear. The detector could use less hand-set thresholds, for example colour ranges estimated from the first frame, and the pins would be easier to see if they had a feature narrower than their body. Finally, a re-measurement of the ball from close range just before the swing, which the closed-loop planner does, is the correction we would restore first.

## Team

Tiger Zhang, Namwook Lee, Divit Chopra and Alok Thakrar.

By the commit history, Tiger Zhang built the first full simulation and perception pipeline with the front-mounted funnel, wrote the November audit of the simulator, wrote the pin and ball detectors that ran on the robot, and ran the hardware sessions. Namwook Lee wrote the original MuJoCo feasibility study of ram, bat and kicker designs, built the point-cloud and depth-camera perception variant and the ball-only bat demonstration, and maintained the team repository. Alok Thakrar designed and printed the bat and the pins, built the simulator model from the ROBOTIS TurtleBot3 mesh, wrote the closed-loop bat planner and launch tables, the safety node and the deployment tools, and ran the sensitivity study in Figure 6. Divit Chopra was part of the team throughout.

## Additional materials

- Code, CAD and the deployment guide are in the team's repository. It is currently private; we can open it on request.
- The bat's CAD is parametric and checked automatically against the robot's mesh, so the numbers on this page come from the same source files that produced the prints.
- The simulator model of the robot is ROBOTIS's own MuJoCo TurtleBot3 Burger, with the printed bat and pins added.
- Course project guidelines: *EECS/ME C106A/206A Final Project Guidelines, Fall 2026*.

Parts of the code, the CAD scripts and the figures were produced with the help of Claude Code, an AI coding assistant. We reviewed what it wrote and tested it in simulation or on the robot, and the design decisions and the interpretation of results are ours.
