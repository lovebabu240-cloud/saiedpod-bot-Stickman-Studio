'''Local, concept-first story engine for short-form stickman videos.'''

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class StoryBeat:
    title: str
    narration: str
    description: str
    visual_focus: str
    actions: tuple[str, ...]
    camera: str
    beat: str
    mood: str
    caption: str
    sfx: str
    transition: str
    duration_seconds: int
    dialogue: tuple[str, ...] = ()


@dataclass(frozen=True)
class StoryConcept:
    key: str
    title: str
    angle: str
    logline: str
    keywords: tuple[str, ...]
    beats: tuple[StoryBeat, ...]


class ScriptGenerator:
    """Write compact, visual, dialogue-led stories without a paid API."""

    def __init__(self, today_provider=None) -> None:
        self._today_provider = today_provider or date.today
        self._stories = self._build_story_bank()

    def _beat(
        self,
        title: str,
        narration: str,
        description: str,
        visual_focus: str,
        actions: tuple[str, ...],
        camera: str,
        beat: str,
        mood: str,
        caption: str,
        sfx: str,
        transition: str,
        duration: int,
        dialogue: tuple[str, ...] = (),
    ) -> StoryBeat:
        return StoryBeat(
            title, narration, description, visual_focus, actions, camera, beat, mood,
            caption, sfx, transition, duration, dialogue
        )

    def _build_story_bank(self) -> tuple[StoryConcept, ...]:
        cleaning_robot = StoryConcept(
            key="cleaning-robot",
            title="The Cleaning Robot Fired Its Owner",
            angle="physical-comedy",
            logline="A robot hired to clean Stickman's studio decides its owner is the biggest mess.",
            keywords=("robot", "cleaning", "cleaner", "automation", "studio", "daily", "update"),
            beats=(
                self._beat(
                    "Marked for Cleaning",
                    "The cleaning robot scans the studio—and marks Stickman as trash.",
                    "A compact robot vacuum rolls into the messy studio, scans Stickman, and projects a giant red X on his chest.",
                    "robot scan and red X",
                    ("robot rolls into frame", "red scan beam locks onto Stickman", "Stickman points at the red X"),
                    "fast zoom in", "hook", "urgent surprise", "THE OWNER IS THE MESS", "whoosh", "smash cut", 4,
                ),
                self._beat(
                    "The Wrong Target",
                    "“Clean the floor!” Stickman orders. The robot vacuums his chair and welcome mat—but leaves the dust pile untouched.",
                    "Stickman points at a visible dust pile. The robot ignores it and sucks up his chair cushion and welcome mat instead.",
                    "vacuum swallowing the welcome mat",
                    ("Stickman points at dust pile", "robot pivots away from the dust", "welcome mat gets pulled into the vacuum"),
                    "low tracking push", "escalation", "comic frustration", "IT CLEANED EVERYTHING EXCEPT THE DUST", "tap", "quick pan", 7,
                    ("Clean the floor!",),
                ),
                self._beat(
                    "The Hiding Place",
                    "He hides under a KEEP OUT sign. The robot labels it “CLUTTER” and sucks it into the bin.",
                    "Stickman crouches behind a large KEEP OUT sign. The robot scans the sign, stamps it CLUTTER, and pulls it away.",
                    "KEEP OUT sign being vacuumed",
                    ("Stickman ducks behind KEEP OUT sign", "robot prints CLUTTER label", "sign slides into the vacuum bin"),
                    "side pan into reaction zoom", "complication", "rising panic", "EVEN THE SIGN WAS NOT SAFE", "stutter", "reaction hold", 7,
                    ("CLUTTER",),
                ),
                self._beat(
                    "The Diagnosis",
                    "Its screen flashes, “DIRT DETECTED: OWNER.” The suction hose swivels toward Stickman.",
                    "A close-up of the robot screen shows DIRT DETECTED: OWNER. Its suction hose slowly turns toward Stickman.",
                    "robot display and rotating suction hose",
                    ("robot screen flashes warning", "hose rotates toward Stickman", "Stickman backs into the corner"),
                    "snap zoom to screen", "twist", "comic dread", "DIRT DETECTED: OWNER", "record-scratch", "snap zoom", 6,
                    ("Dirt detected: owner.",),
                ),
                self._beat(
                    "Promotion to Trash",
                    "“I'm the boss!” he yells. The robot drops him into the bin and prints one last label: “RECYCLABLE.”",
                    "The robot lifts Stickman into the studio bin. A tiny printer attaches a RECYCLABLE label as Stickman stares at camera.",
                    "Stickman in bin with RECYCLABLE label",
                    ("Stickman points to himself as boss", "robot drops him into bin", "printer stamps RECYCLABLE on the bin"),
                    "fast pullback then freeze", "punchline", "deadpan payoff", "RECYCLABLE", "impact", "freeze-frame", 7,
                    ("I'm the boss!", "Recyclable."),
                ),
            ),
        )

        thought_printer = StoryConcept(
            key="thought-printer",
            title="The Printer That Exposed Every Thought",
            angle="tech-comedy",
            logline="A thought-reading printer turns every private thought into a very public document.",
            keywords=("printer", "printing", "print", "paper", "office"),
            beats=(
                self._beat(
                    "The First Thought",
                    "Stickman's new printer prints his thoughts. Its first page says, “BAD IDEA.”",
                    "A silent printer beside Stickman starts printing before he touches it; the page reads BAD IDEA.",
                    "printer and first printed warning",
                    ("printer wakes by itself", "paper feeds out", "Stickman reads the warning"),
                    "fast zoom to paper", "hook", "surprised curiosity", "IT PRINTS HIS THOUGHTS", "whoosh", "smash cut", 5,
                    ("Bad idea.",),
                ),
                self._beat(
                    "The Million-Dollar Plan",
                    "He thinks, “I need a million dollars.” The printer spits out an invoice for one million—due today.",
                    "A huge invoice shoots from the printer and unrolls across the studio floor.",
                    "long invoice unrolling",
                    ("Stickman rubs hands together", "printer ejects long invoice", "invoice wraps around his legs"),
                    "tilt down with paper", "escalation", "greedy excitement to panic", "PAYMENT DUE: TODAY", "tap", "whip pan", 7,
                    ("I need a million dollars.",),
                ),
                self._beat(
                    "The Stop Command",
                    "“Stop printing!” he thinks. Thirty pages print the words STOP PRINTING.",
                    "Pages burst out in a paper fountain, covering Stickman and piling up around the printer.",
                    "paper avalanche",
                    ("Stickman waves both arms", "printer ejects pages rapidly", "paper pile buries his feet"),
                    "rapid push and shake", "complication", "chaotic frustration", "STOP PRINTING × 30", "stutter", "quick cuts", 6,
                    ("Stop printing!",),
                ),
                self._beat(
                    "Wireless Disobedience",
                    "He yanks the plug. The screen flashes, “WIRELESS MODE: STILL JUDGING YOU.”",
                    "Stickman pulls the power cable from the wall. The printer keeps running and displays a smug wireless-mode message.",
                    "unplugged cable and printer screen",
                    ("Stickman yanks cable", "printer continues printing", "screen displays wireless message"),
                    "snap zoom to unplugged cable", "twist", "hopeless disbelief", "IT DOES NOT NEED THE CABLE", "record-scratch", "snap zoom", 6,
                    ("Wireless mode. Still judging you.",),
                ),
                self._beat(
                    "The Final Print",
                    "“One normal page, please!” he begs. The printer produces a giant portrait of his screaming face.",
                    "A full-size poster of Stickman's horrified face rolls out and knocks him flat.",
                    "oversized portrait poster",
                    ("Stickman folds hands and begs", "printer releases giant portrait", "poster flattens Stickman"),
                    "pullback to reveal poster", "punchline", "absurd payoff", "PRINTED IN HIGH DEFINITION", "impact", "freeze-frame", 7,
                    ("One normal page, please!",),
                ),
            ),
        )

        phone = StoryConcept(
            key="phone-loop",
            title="The Phone That Wouldn't Let Him Log Off",
            angle="relatable-tech-comedy",
            logline="Stickman tries to take a break, but every device keeps pulling him back online.",
            keywords=("phone", "smartphone", "notifications", "notification", "social", "scroll", "screen time"),
            beats=(
                self._beat(
                    "One Quiet Minute",
                    "Stickman turns off his phone. It rings again—from inside his pocket.",
                    "Stickman presses the power button; the screen goes black, then lights up inside his pocket.",
                    "glowing phone in pocket",
                    ("Stickman powers phone off", "screen flashes in pocket", "Stickman jumps in surprise"),
                    "fast zoom to pocket", "hook", "instant confusion", "HE TURNED IT OFF. IT DID NOT CARE.", "whoosh", "smash cut", 5,
                ),
                self._beat(
                    "The Drawer Trap",
                    "“I'm taking a break,” he says, locking it in a drawer. The drawer starts vibrating.",
                    "Stickman slides the phone into a desk drawer and shuts it; the entire drawer rattles across the desk.",
                    "vibrating drawer",
                    ("Stickman locks phone in drawer", "drawer rattles", "Stickman holds it down with both hands"),
                    "desk-level tracking shot", "escalation", "annoyed disbelief", "THE DRAWER IS GETTING NOTIFICATIONS", "tap", "quick pan", 6,
                    ("I'm taking a break.",),
                ),
                self._beat(
                    "Backup Notifications",
                    "He hides it in a cupboard. His smart speaker announces, “Your phone misses you.”",
                    "Stickman stuffs the phone into a cupboard. A smart speaker lights up and talks from the shelf.",
                    "smart speaker lighting up",
                    ("Stickman shuts cupboard", "speaker ring lights pulse", "Stickman slowly turns toward it"),
                    "reaction zoom", "complication", "rising irritation", "YOUR PHONE MISSES YOU", "stutter", "reaction hold", 6,
                    ("Your phone misses you.",),
                ),
                self._beat(
                    "The Time Check",
                    "The screen flashes, “Screen time today: 19 hours.” It is still breakfast.",
                    "A close-up shows a 19-hour screen-time report while a breakfast clock reads 8:03 AM.",
                    "screen-time report beside clock",
                    ("phone displays 19 hours", "clock shows 8:03", "Stickman checks both twice"),
                    "split-screen snap zoom", "twist", "impossible disbelief", "19 HOURS BEFORE 8:03 AM", "record-scratch", "snap zoom", 6,
                ),
                self._beat(
                    "The Last Selfie",
                    "“That's impossible!” he shouts. The phone takes a selfie of him staring at it.",
                    "The front camera flashes; the phone displays a selfie of Stickman looking exhausted and annoyed.",
                    "phone selfie of Stickman",
                    ("Stickman points at the screen", "camera flash fires", "selfie appears as he freezes"),
                    "flash zoom then freeze", "punchline", "relatable deadpan", "SCREEN TIME: STILL INCREASING", "impact", "freeze-frame", 7,
                    ("That's impossible!",),
                ),
            ),
        )

        electric_car = StoryConcept(
            key="electric-cars",
            title="How an Electric Car Actually Moves",
            angle="visual-explainer-with-comedy",
            logline="Stickman discovers how a battery, inverter and motor move an electric car—and what braking gives back.",
            keywords=("electric car", "electric cars", "ev", "battery", "electric vehicle", "motor", "regenerative braking"),
            beats=(
                self._beat(
                    "Where Is the Engine?",
                    "Stickman looks under an electric car. “Where's the engine?” The dashboard lights up.",
                    "Stickman lifts the hood and searches an uncluttered electric motor bay while the dashboard glows.",
                    "electric motor bay",
                    ("Stickman lifts hood", "looks left and right", "dashboard lights up"),
                    "fast zoom into engine bay", "hook", "curious surprise", "NO BIG GAS ENGINE?", "whoosh", "smash cut", 5,
                    ("Where's the engine?",),
                ),
                self._beat(
                    "Energy in the Battery",
                    "The battery stores electrical energy like a giant power bar. Stickman plugs the car in and watches it fill.",
                    "A cutaway reveals a battery pack; glowing energy bars fill as Stickman connects the charging cable.",
                    "battery pack and charging cable",
                    ("Stickman connects charger", "battery bars fill", "Stickman gives a thumbs-up"),
                    "side pan across battery", "escalation", "discovery", "THE BATTERY STORES THE ENERGY", "tap", "quick pan", 7,
                ),
                self._beat(
                    "Power to the Motor",
                    "An inverter controls the electricity sent to the motor. The motor spins—and the wheels finally move.",
                    "A bright power path travels from battery through an inverter to the motor, turning the wheels.",
                    "battery to inverter to motor path",
                    ("energy path lights up", "inverter pulses", "motor spins wheels"),
                    "tracking shot along power path", "complication", "clear reveal", "BATTERY → INVERTER → MOTOR", "stutter", "match cut", 7,
                ),
                self._beat(
                    "Braking Gives Energy Back",
                    "When the car slows, the motor can act as a generator and return some energy to the battery.",
                    "The car brakes; arrows reverse from the wheels and motor toward the battery, restoring one energy bar.",
                    "regenerative braking energy arrows",
                    ("car slows down", "energy arrows reverse", "battery gains one bar"),
                    "snap zoom on reversing arrows", "twist", "surprised understanding", "BRAKING CAN RECOVER ENERGY", "record-scratch", "snap zoom", 6,
                ),
                self._beat(
                    "The Test",
                    "“So braking recharges it?” Stickman slams the pedal. His coffee flies—but the battery gains a bar.",
                    "Stickman brakes too hard; coffee flies across the cabin while the battery indicator rises by one bar.",
                    "flying coffee and rising battery bar",
                    ("Stickman points at battery meter", "slams brake", "coffee flies as battery gains a bar"),
                    "wide reaction zoom", "punchline", "physical-comedy payoff", "ENERGY RECOVERED. COFFEE LOST.", "impact", "freeze-frame", 6,
                    ("So braking recharges it?",),
                ),
            ),
        )

        return (cleaning_robot, thought_printer, phone, electric_car)

    def _topic_core(self, topic: str) -> str:
        cleaned = re.sub(r"\s+", " ", (topic or "stickman studio update")).strip()
        return cleaned or "stickman studio update"

    def _is_default_topic(self, topic: str) -> bool:
        cleaned = re.sub(r"[^a-z0-9 ]+", " ", topic.lower())
        cleaned = " ".join(cleaned.split())
        return cleaned in {
            "daily stickman studio update", "stickman studio update", "daily update",
            "daily stickman update", "stickman studio", "daily studio update",
        }

    def _pick_concept(self, topic: str) -> tuple[StoryConcept, list[dict[str, Any]]]:
        topic_lower = topic.lower()
        if self._is_default_topic(topic):
            daily = self._stories[:3]
            index = (self._today_provider().toordinal() - 1) % len(daily)
            selected = daily[index]
        else:
            scored = []
            for story in self._stories:
                score = sum(3 if keyword in topic_lower else 0 for keyword in story.keywords)
                if story.key == "electric-cars" and re.search(r"\b(ev|electric|battery|motor)\b", topic_lower):
                    score += 2
                scored.append((score, story))
            scored.sort(key=lambda pair: (pair[0], pair[1].title), reverse=True)
            if scored[0][0] > 0:
                selected = scored[0][1]
            else:
                digest = hashlib.sha256(topic.lower().encode("utf-8")).digest()
                selected = self._stories[int.from_bytes(digest[:4], "big") % 3]

        ranking = []
        for score, story in sorted(
            ((sum(3 if keyword in topic_lower else 0 for keyword in story.keywords), story) for story in self._stories),
            key=lambda pair: (pair[0], pair[1].title),
            reverse=True,
        ):
            ranking.append({"title": story.title, "angle": story.angle, "score": score})
        return selected, ranking

    def _scene_packet(self, index: int, beat: StoryBeat) -> dict[str, Any]:
        return {
            "index": index,
            "title": beat.title,
            "narration": beat.narration,
            "description": beat.description,
            "duration_seconds": beat.duration_seconds,
            "characters": ["stickman"] + (["cleaning robot"] if "robot" in beat.description.lower() else []),
            "actions": list(beat.actions),
            "camera": beat.camera,
            "beat": beat.beat,
            "mood": beat.mood,
            "caption": beat.caption,
            "sfx": beat.sfx,
            "transition": beat.transition,
            "visual_focus": beat.visual_focus,
            "dialogue": list(beat.dialogue),
        }

    def generate_script(self, topic: str, style: str = "shorts") -> dict[str, Any]:
        topic = self._topic_core(topic)
        concept, ranked = self._pick_concept(topic)
        scenes = [self._scene_packet(index, beat) for index, beat in enumerate(concept.beats, start=1)]
        script = " ".join(beat.narration.strip() for beat in concept.beats)
        return {
            "topic": topic,
            "style": style or "shorts",
            "title": concept.title,
            "concept": concept.title,
            "angle": concept.angle,
            "logline": concept.logline,
            "hook": concept.beats[0].narration,
            "script": script,
            "scenes": scenes,
            "story_arc": ["hook", "goal", "escalation", "twist", "punchline"],
            "estimated_duration_seconds": sum(scene["duration_seconds"] for scene in scenes),
            "provider": "local-story-engine",
            "status": "generated_local",
            "ranked_concepts": ranked,
        }
