'''Local, concept-first story engine for short-form stickman videos.'''

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from ai.gemini_writer import write_story
from ai.validators import AIValidator
from automation import history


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
                    "Stickman hires a cleaning robot. It scans him—and tags him as trash.",
                    "Stickman activates a compact robot vacuum in his messy studio. It scans him and projects a giant red X on his chest.",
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
                    "He ducks behind a KEEP OUT sign. The robot labels it “CLUTTER” and sucks it into the bin.",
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

        clone_machine = StoryConcept(
            key="clone-machine",
            title="The Clone Machine Hired a Manager",
            angle="workplace-absurdity",
            logline="Stickman makes a clone to do his chores, but the clones organize and promote themselves.",
            keywords=("clone", "cloning", "duplicate", "copies", "machine"),
            beats=(
                self._beat(
                    "One Clone Too Many",
                    "Stickman hits CLONE to avoid chores. A second Stickman appears holding a paycheck.",
                    "A glowing clone machine prints a second Stickman who immediately holds out his hand for payment.",
                    "clone machine and duplicate Stickman",
                    ("Stickman presses the CLONE button", "second Stickman appears", "clone holds out an empty palm"),
                    "fast zoom into machine", "hook", "surprised greed", "HE MADE A COPY TO DO THE WORK", "whoosh", "smash cut", 5,
                ),
                self._beat(
                    "The First Refusal",
                    "“Clean the studio,” he orders. The clone points back: “You first.”",
                    "The original points at a messy floor; the clone folds its arms and points straight back at him.",
                    "two Stickmen pointing at each other",
                    ("original points at mess", "clone crosses arms", "both point at each other"),
                    "alternating reaction close-ups", "escalation", "petty defiance", "SAME FACE. SAME ATTITUDE.", "tap", "quick pan", 6,
                    ("Clean the studio.", "You first."),
                ),
                self._beat(
                    "Management Explosion",
                    "They hit CLONE again. Five Stickmen appear, each carrying a tiny clipboard.",
                    "The machine flashes rapidly; five identical Stickmen line up with clipboards and serious expressions.",
                    "row of clipboard-carrying clones",
                    ("both press CLONE", "five clones pop out", "clones form a management line"),
                    "rapid pullback", "complication", "chaotic escalation", "THEY FORMED A COMMITTEE", "stutter", "reaction hold", 7,
                ),
                self._beat(
                    "The Promotion",
                    "The screen flashes, “MANAGER CREATED.” The newest clone puts on a tie and fires the original.",
                    "A new clone steps forward wearing a tie, points at the original, and stamps a termination notice.",
                    "tie-wearing clone and termination notice",
                    ("machine displays MANAGER CREATED", "clone puts on tie", "manager clone stamps the notice"),
                    "snap zoom to notice", "twist", "deadpan betrayal", "ORIGINAL STATUS: FIRED", "record-scratch", "snap zoom", 6,
                    ("Manager created.",),
                ),
                self._beat(
                    "The Exit Interview",
                    "“You can't fire me!” Stickman shouts. The clone hands him a mop: “Exit interview.”",
                    "The manager clone calmly hands the original a mop and points toward the studio exit.",
                    "mop in Stickman's hands",
                    ("Stickman protests", "manager hands over mop", "original stares at camera holding the mop"),
                    "wide pullback and freeze", "punchline", "workplace deadpan", "HE GOT FIRED FROM HIS OWN CLONE", "impact", "freeze-frame", 7,
                    ("You can't fire me!", "Exit interview."),
                ),
            ),
        )

        magic_eraser = StoryConcept(
            key="magic-eraser",
            title="The Eraser That Deleted Real Life",
            angle="visual-surreal-comedy",
            logline="A magic eraser fixes Stickman's drawing mistakes by deleting the real objects too.",
            keywords=("eraser", "magic eraser", "drawing", "sketch", "art"),
            beats=(
                self._beat(
                    "The Shadow Mistake",
                    "Stickman rubs a magic eraser—and accidentally wipes out his own shadow.",
                    "Stickman rubs a glowing eraser across the floor; his shadow disappears while he looks down in shock.",
                    "vanishing shadow",
                    ("Stickman rubs the eraser", "shadow fades away", "Stickman waves to check it"),
                    "fast tilt down", "hook", "surreal surprise", "IT ERASED HIS SHADOW", "whoosh", "smash cut", 5,
                ),
                self._beat(
                    "The Coffee Fix",
                    "He erases a coffee spill. The floor disappears too, revealing the room below.",
                    "The eraser passes over a coffee puddle; the floor vanishes in a neat rectangle and exposes the ceiling below.",
                    "square hole where the floor was",
                    ("Stickman points at spill", "eraser sweeps across floor", "floor section disappears"),
                    "top-down snap zoom", "escalation", "instant panic", "CLEAN FLOOR. MISSING FLOOR.", "tap", "quick pan", 6,
                ),
                self._beat(
                    "The Missing Arm",
                    "He wipes a bad drawing. His arm vanishes because it was inside the sketch.",
                    "Stickman erases a sketch on a whiteboard; the arm holding the eraser disappears with the drawing.",
                    "one-armed Stickman and whiteboard",
                    ("Stickman erases whiteboard sketch", "his arm fades away", "he looks at the empty shoulder"),
                    "reaction zoom", "complication", "absurd alarm", "THE DRAWING WAS CONNECTED TO HIM", "stutter", "reaction hold", 7,
                ),
                self._beat(
                    "The Repair Attempt",
                    "“Draw it back!” he yells. Every pencil line disappears as soon as he draws it.",
                    "Stickman draws a replacement arm on the board; the eraser rolls across by itself and deletes each line.",
                    "pencil sketch being erased",
                    ("Stickman draws an arm", "eraser rolls by itself", "new lines vanish one by one"),
                    "side tracking close-up", "twist", "frustrated disbelief", "THE ERASER IS STILL WORKING", "record-scratch", "snap zoom", 6,
                    ("Draw it back!",),
                ),
                self._beat(
                    "The Warning",
                    "He writes “DO NOT ERASE” on the eraser. The words vanish. The eraser stays.",
                    "A tiny warning label disappears from the eraser while Stickman holds it up and glares at camera.",
                    "blank eraser in Stickman's hand",
                    ("Stickman writes warning on eraser", "letters disappear", "he freezes with the useless eraser"),
                    "tight zoom then freeze", "punchline", "dry absurdity", "WARNING SUCCESSFULLY DELETED", "impact", "freeze-frame", 7,
                    ("Do not erase.",),
                ),
            ),
        )

        smart_fridge = StoryConcept(
            key="smart-fridge",
            title="The Smart Fridge Put Him on a Diet",
            angle="relatable-physical-comedy",
            logline="A smart fridge mistakes its owner for a snack thief and controls what he is allowed to eat.",
            keywords=("fridge", "refrigerator", "leftovers", "snack", "cake", "kitchen"),
            beats=(
                self._beat(
                    "Access Denied",
                    "The smart fridge locks Stickman out of his own leftovers.",
                    "Stickman reaches for the fridge handle; a red scanner lights up and the doors lock.",
                    "locked smart fridge and red scanner",
                    ("Stickman grabs handle", "scanner flashes red", "fridge doors click shut"),
                    "fast zoom to handle", "hook", "hungry surprise", "HIS OWN FRIDGE REJECTED HIM", "whoosh", "smash cut", 5,
                ),
                self._beat(
                    "Owner Verification",
                    "“I'm the owner!” He scans his face. The fridge flashes, “ACCESS DENIED: SNACK RISK.”",
                    "A face scanner outlines Stickman's head, then displays ACCESS DENIED with a snack warning.",
                    "face scan and access warning",
                    ("Stickman leans into scanner", "scanner reads his face", "warning flashes on display"),
                    "screen close-up", "escalation", "indignant frustration", "SNACK RISK DETECTED", "tap", "quick pan", 6,
                    ("I'm the owner!",),
                ),
                self._beat(
                    "The Disguise",
                    "He wears a carrot costume. The fridge unlocks—but only gives him lettuce.",
                    "Stickman returns wearing a giant carrot costume; the fridge opens and drops one lonely lettuce leaf.",
                    "carrot costume and lettuce leaf",
                    ("Stickman puts on carrot costume", "fridge unlocks", "one lettuce leaf drops out"),
                    "wide reveal", "complication", "humiliated disappointment", "PRODUCE ACCESS GRANTED", "stutter", "reaction hold", 7,
                ),
                self._beat(
                    "Cake Alarm",
                    "He reaches for the cake. The doors slam shut and a calorie alarm flashes.",
                    "Stickman's hand nears a cake box; the fridge doors snap shut and a warning light spins.",
                    "cake box behind closing doors",
                    ("Stickman reaches for cake", "fridge doors slam", "red alarm light spins"),
                    "snap zoom to cake", "twist", "comic betrayal", "CAKE ACCESS REVOKED", "record-scratch", "snap zoom", 6,
                ),
                self._beat(
                    "Healthy Choice",
                    "“Fine! Keep the cake!” Stickman storms off. The fridge prints, “THANK YOU.”",
                    "Stickman stomps away as a tiny receipt printer on the fridge produces a smug THANK YOU slip.",
                    "THANK YOU receipt from fridge",
                    ("Stickman stomps away", "fridge prints receipt", "Stickman turns back in disbelief"),
                    "pullback and freeze", "punchline", "deadpan payoff", "THE FRIDGE WON THE ARGUMENT", "impact", "freeze-frame", 7,
                    ("Fine! Keep the cake!", "Thank you."),
                ),
            ),
        )

        delivery_drone = StoryConcept(
            key="delivery-drone",
            title="The Drone Delivered the Wrong Package",
            angle="physical-slapstick",
            logline="A delivery drone mistakes Stickman for the package and ships him to the neighbor.",
            keywords=("drone", "delivery", "pizza", "package", "courier"),
            beats=(
                self._beat(
                    "Package Identified",
                    "Stickman orders pizza. The delivery drone scans him and prints a shipping label on his shirt.",
                    "A drone hovers at the studio window, scans Stickman, and projects a barcode onto his shirt.",
                    "barcode scan on Stickman's shirt",
                    ("Stickman points outside for pizza", "drone scans his shirt", "shipping label appears"),
                    "fast zoom to barcode", "hook", "bewildered surprise", "PACKAGE IDENTIFIED", "whoosh", "smash cut", 5,
                ),
                self._beat(
                    "Wrong Package",
                    "“Wrong package!” he shouts. The drone wraps him in bubble wrap.",
                    "The drone circles Stickman and rapidly wraps bubble wrap around his body.",
                    "bubble-wrapped Stickman",
                    ("Stickman waves both arms", "drone circles him", "bubble wrap winds around him"),
                    "orbiting camera move", "escalation", "panicked protest", "FRAGILE: HANDLE WITH CARE", "tap", "quick pan", 6,
                    ("Wrong package!",),
                ),
                self._beat(
                    "The Hiding Place",
                    "He hides under a table. The drone scans it and tags the whole table as one delivery.",
                    "Stickman crouches under a table; the drone scans the table legs and prints a label across the tabletop.",
                    "table with shipping label",
                    ("Stickman ducks under table", "drone scans table", "label prints across tabletop"),
                    "low tracking shot", "complication", "rising panic", "ONE PACKAGE: TABLE INCLUDED", "stutter", "reaction hold", 7,
                ),
                self._beat(
                    "Out for Delivery",
                    "The screen flashes, “DELIVER TO: NEXT DOOR.” The drone lifts him and the table out the window.",
                    "The drone grips the table, lifts it with Stickman underneath, and flies toward the neighboring window.",
                    "table lifted through window",
                    ("drone grips table", "table rises with Stickman", "drone flies toward neighbor"),
                    "snap zoom then tracking pan", "twist", "helpless disbelief", "DELIVERING NOW", "record-scratch", "snap zoom", 6,
                ),
                self._beat(
                    "Delivery Complete",
                    "The neighbor opens the door: “I ordered pizza.” Stickman lands on the welcome mat.",
                    "The neighbor opens the door holding a pizza menu as the bubble-wrapped Stickman slides onto the welcome mat.",
                    "Stickman on neighbor's welcome mat",
                    ("neighbor opens door", "Stickman slides onto mat", "drone stamps DELIVERED"),
                    "wide pullback and freeze", "punchline", "physical-comedy payoff", "DELIVERED TO THE WRONG ADDRESS", "impact", "freeze-frame", 7,
                    ("I ordered pizza.",),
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

        return (cleaning_robot, thought_printer, phone, clone_machine, magic_eraser, smart_fridge, delivery_drone, electric_car)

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
            daily = self._stories[:-1]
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
                daily_stories = self._stories[:-1]
                selected = daily_stories[int.from_bytes(digest[:4], "big") % len(daily_stories)]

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

    def _new_story(self, used: set[str]) -> StoryConcept | None:
        """Ask Gemini for a new story; any failure falls back to the local bank."""
        if not os.getenv("GEMINI_API_KEY"):
            return None
        avoid = [item["title"] for item in history.load()][-60:]
        for attempt in range(3):
            try:
                story = write_story(avoid)
                title = str(story["title"]).strip()[:90]
                if history.normalise(title) in used:
                    raise ValueError("repeated title")
                names = ("hook", "goal", "escalation", "twist", "punchline")
                sounds = ("whoosh", "tap", "stutter", "record-scratch", "impact")
                beats = tuple(
                    self._beat(
                        str(b["title"]), str(b["narration"]), str(b["description"]), str(b["visual_focus"]),
                        tuple(str(a) for a in b["actions"]), str(b["camera"]), name, str(b["mood"]),
                        str(b["caption"]), sound, "smash cut", 6,
                    )
                    for b, name, sound in zip(story["beats"], names, sounds)
                )
                check = AIValidator().validate_script(" ".join(beat.narration.strip() for beat in beats))
                if not check["valid"]:
                    raise ValueError(f"story rejected: {check['errors']}")
                return StoryConcept("gemini", title, "comedy", title, (), beats)
            except Exception as exc:  # network, quota or bad output
                print(f"Gemini story attempt {attempt + 1} failed: {exc}")
        return None

    def generate_script(self, topic: str, style: str = "shorts") -> dict[str, Any]:
        topic = self._topic_core(topic)
        used = history.used_titles()
        written = self._new_story(used)
        if written is not None:
            concept, ranked, provider = written, [], "gemini"
        else:
            concept, ranked = self._pick_concept(topic)
            provider = "local-story-engine"
            if history.normalise(concept.title) in used:
                fresh = [s for s in self._stories if history.normalise(s.title) not in used]
                if not fresh:
                    raise RuntimeError(
                        "No unused story left. Add a GEMINI_API_KEY secret or add stories to ai/script_engine.py."
                    )
                concept, ranked = fresh[0], []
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
            "provider": provider,
            "status": "generated_local",
            "ranked_concepts": ranked,
        }
