#!/usr/bin/env python3
"""
Conscious Dialogue System
=========================

Implements LLM Game Master patterns from arXiv:2511.15504 integrated with
consciousness-enhanced NPC collectives for emergent dialogue behaviors.

Key Features:
1. Faction-specific slang and dialogue styles
2. Practice Box tracking (player learns NPC vocabulary)
3. Implicit recasting (NPCs model phrases naturally)
4. Consciousness-aware dialogue (Phi affects NPC coordination in conversation)
5. Post-session feedback and rapport tracking

Based on:
- "Game Master LLM" paper (Task-Based Role-Playing)
- IIT Phi consciousness metrics from conscious_collective_agency.py
- Oracle Engine lore system
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import random
import time

logger = logging.getLogger(__name__)


# ============================================================================
# FACTION SLANG DEFINITIONS
# ============================================================================

class Faction(Enum):
    CORPO = "Corpo"
    NOMAD = "Nomad"
    STREET = "Street"
    NEUTRAL = "Neutral"


@dataclass
class SlangPhrase:
    """A faction-specific slang phrase."""
    phrase: str
    meaning: str
    example: str
    faction: Faction
    difficulty: int = 1  # 1=common, 2=insider, 3=secret
    
    def to_dict(self) -> Dict:
        return {
            'phrase': self.phrase,
            'meaning': self.meaning,
            'example': self.example,
            'faction': self.faction.value,
            'difficulty': self.difficulty
        }


# Faction slang dictionaries
FACTION_SLANG: Dict[Faction, List[SlangPhrase]] = {
    Faction.CORPO: [
        SlangPhrase(
            phrase="flatline",
            meaning="terminate, kill, or shut down permanently",
            example="The board decided to flatline the project after the data breach.",
            faction=Faction.CORPO,
            difficulty=1
        ),
        SlangPhrase(
            phrase="chrome",
            meaning="cybernetic enhancements or augmentations",
            example="She's running top-shelf chrome - neural interface, reflex boosters.",
            faction=Faction.CORPO,
            difficulty=1
        ),
        SlangPhrase(
            phrase="ice",
            meaning="intrusion countermeasures electronics (security software)",
            example="Their servers are protected by military-grade ice.",
            faction=Faction.CORPO,
            difficulty=2
        ),
        SlangPhrase(
            phrase="zeroed",
            meaning="had all assets seized and identity erased",
            example="After the scandal, the executive was zeroed overnight.",
            faction=Faction.CORPO,
            difficulty=2
        ),
        SlangPhrase(
            phrase="eddies",
            meaning="eurodollars, the standard currency",
            example="That gig pays fifty thousand eddies, no questions asked.",
            faction=Faction.CORPO,
            difficulty=1
        ),
        SlangPhrase(
            phrase="preem",
            meaning="premium, excellent, top-tier",
            example="That's preem intel - straight from the boardroom.",
            faction=Faction.CORPO,
            difficulty=1
        ),
        SlangPhrase(
            phrase="delta",
            meaning="leave quickly, get out",
            example="Security's coming - time to delta.",
            faction=Faction.CORPO,
            difficulty=2
        ),
        SlangPhrase(
            phrase="gonk",
            meaning="fool, idiot, incompetent person",
            example="Only a gonk would try to breach Arasaka without backup.",
            faction=Faction.CORPO,
            difficulty=1
        ),
    ],
    
    Faction.NOMAD: [
        SlangPhrase(
            phrase="choom",
            meaning="friend, buddy, close ally",
            example="My choom and I go way back - saved each other's lives out in the Badlands.",
            faction=Faction.NOMAD,
            difficulty=1
        ),
        SlangPhrase(
            phrase="scav",
            meaning="scavenger who harvests cyberware from bodies",
            example="The scavs operate at night in the abandoned sectors.",
            faction=Faction.NOMAD,
            difficulty=1
        ),
        SlangPhrase(
            phrase="ripper",
            meaning="street doctor who installs cyberware",
            example="I know a ripper in Gutterline - clean work, no questions.",
            faction=Faction.NOMAD,
            difficulty=1
        ),
        SlangPhrase(
            phrase="nova",
            meaning="cool, great, impressive",
            example="That ride is nova - custom engine, armored chassis.",
            faction=Faction.NOMAD,
            difficulty=1
        ),
        SlangPhrase(
            phrase="wraith",
            meaning="hostile nomad gang known for highway attacks",
            example="Wraiths hit the convoy at dawn - we barely escaped.",
            faction=Faction.NOMAD,
            difficulty=2
        ),
        SlangPhrase(
            phrase="dustie",
            meaning="someone who lives in the wastelands permanently",
            example="The dusties know every hidden route through the canyons.",
            faction=Faction.NOMAD,
            difficulty=2
        ),
        SlangPhrase(
            phrase="ride or die",
            meaning="absolute loyalty, willing to face death together",
            example="My clan is ride or die - we don't leave anyone behind.",
            faction=Faction.NOMAD,
            difficulty=1
        ),
        SlangPhrase(
            phrase="output",
            meaning="significant other, romantic partner",
            example="My output is waiting back at camp - gotta make this quick.",
            faction=Faction.NOMAD,
            difficulty=2
        ),
    ],
    
    Faction.STREET: [
        SlangPhrase(
            phrase="netrunner",
            meaning="hacker who interfaces directly with the net",
            example="We need a netrunner to crack their security grid.",
            faction=Faction.STREET,
            difficulty=1
        ),
        SlangPhrase(
            phrase="fixer",
            meaning="middleman who arranges jobs and connects people",
            example="Talk to the fixer at Afterlife - she's got a gig for you.",
            faction=Faction.STREET,
            difficulty=1
        ),
        SlangPhrase(
            phrase="input",
            meaning="male romantic partner (counterpart to output)",
            example="Her input is a solo - they make a dangerous pair.",
            faction=Faction.STREET,
            difficulty=2
        ),
        SlangPhrase(
            phrase="ganic",
            meaning="organic, not enhanced with cyberware",
            example="She's fully ganic - doesn't trust chrome.",
            faction=Faction.STREET,
            difficulty=2
        ),
        SlangPhrase(
            phrase="solo",
            meaning="mercenary, hired gun, combat specialist",
            example="The best solos in the city drink at the Afterlife.",
            faction=Faction.STREET,
            difficulty=1
        ),
        SlangPhrase(
            phrase="braindance",
            meaning="recorded experience that can be replayed in your mind",
            example="I got a braindance of the heist - you can see exactly what happened.",
            faction=Faction.STREET,
            difficulty=1
        ),
        SlangPhrase(
            phrase="zeroes",
            meaning="street slang for corporate security (their badges have zeros)",
            example="The zeroes are patrolling heavy tonight - lay low.",
            faction=Faction.STREET,
            difficulty=2
        ),
        SlangPhrase(
            phrase="jack in",
            meaning="connect to the net or a system via neural interface",
            example="Jack in and see what's on their servers.",
            faction=Faction.STREET,
            difficulty=1
        ),
    ],
    
    Faction.NEUTRAL: [
        SlangPhrase(
            phrase="cyberpsycho",
            meaning="someone driven insane by excessive cyberware",
            example="The cyberpsycho tore through the market before MaxTac arrived.",
            faction=Faction.NEUTRAL,
            difficulty=1
        ),
        SlangPhrase(
            phrase="meat",
            meaning="organic body, unaugmented flesh",
            example="Too much chrome and you forget what it's like to be meat.",
            faction=Faction.NEUTRAL,
            difficulty=1
        ),
        SlangPhrase(
            phrase="BD",
            meaning="braindance, recorded sensory experience",
            example="That BD was intense - I could feel everything the actor felt.",
            faction=Faction.NEUTRAL,
            difficulty=1
        ),
    ]
}


# ============================================================================
# NPC PERSONALITY AND DIALOGUE STATE
# ============================================================================

class DialogueTone(Enum):
    HOSTILE = "hostile"
    SUSPICIOUS = "suspicious"
    NEUTRAL = "neutral"
    FRIENDLY = "friendly"
    ALLIED = "allied"


@dataclass
class NPCPersonality:
    """Defines an NPC's dialogue personality and preferences."""
    npc_id: str
    name: str
    faction: Faction
    
    # Personality traits (0-1 scale)
    aggression: float = 0.5
    trust_default: float = 0.3
    verbosity: float = 0.5
    formality: float = 0.5
    
    # Dialogue preferences
    favorite_slang: List[str] = field(default_factory=list)
    topics_of_interest: List[str] = field(default_factory=list)
    secrets: List[str] = field(default_factory=list)
    
    # Visual cues
    portrait_states: Dict[DialogueTone, str] = field(default_factory=dict)


@dataclass
class DialogueState:
    """Tracks dialogue state with an NPC."""
    npc_id: str
    
    # Relationship
    trust: float = 0.3
    rapport: float = 0.0
    times_met: int = 0
    
    # Current conversation
    tone: DialogueTone = DialogueTone.NEUTRAL
    topics_discussed: List[str] = field(default_factory=list)
    slang_used_by_player: Set[str] = field(default_factory=set)
    slang_modeled_by_npc: Set[str] = field(default_factory=set)
    
    # Memory
    player_promises: List[str] = field(default_factory=list)
    player_betrayals: List[str] = field(default_factory=list)
    gifts_received: List[str] = field(default_factory=list)
    
    def update_trust(self, delta: float):
        """Update trust with bounds."""
        self.trust = np.clip(self.trust + delta, 0.0, 1.0)
        
    def update_rapport(self, delta: float):
        """Update rapport with bounds."""
        self.rapport = np.clip(self.rapport + delta, -1.0, 1.0)


# ============================================================================
# PRACTICE BOX - SLANG LEARNING TRACKER
# ============================================================================

@dataclass
class PracticeBoxEntry:
    """Tracks a player's practice of a specific slang phrase."""
    phrase: SlangPhrase
    times_heard: int = 0  # NPC modeled it
    times_used: int = 0   # Player used it
    correctly_used: int = 0
    first_heard: Optional[float] = None
    first_used: Optional[float] = None
    
    @property
    def status(self) -> str:
        """Return color status: red (1 use), green (2+ uses), gray (0)."""
        if self.times_used >= 2:
            return "green"
        elif self.times_used == 1:
            return "red"
        return "gray"
    
    @property
    def mastery(self) -> float:
        """Return mastery level 0-1."""
        if self.times_used == 0:
            return 0.0
        accuracy = self.correctly_used / max(1, self.times_used)
        exposure = min(1.0, self.times_heard / 3.0)  # Cap at 3 exposures
        practice = min(1.0, self.times_used / 3.0)   # Cap at 3 uses
        return 0.3 * exposure + 0.3 * practice + 0.4 * accuracy


class PracticeBox:
    """
    Tracks player's learning of faction slang.
    
    Based on the Practice Box from the Game Master LLM paper:
    - Displays target phrases with meanings
    - Tracks usage (color-coded: gray->red->green)
    - Provides occasional reminders
    """
    
    def __init__(self, target_phrases: List[SlangPhrase] = None):
        self.entries: Dict[str, PracticeBoxEntry] = {}
        self.target_phrases = target_phrases or []
        
        for phrase in self.target_phrases:
            self.entries[phrase.phrase.lower()] = PracticeBoxEntry(phrase=phrase)
    
    def add_phrase(self, phrase: SlangPhrase):
        """Add a new phrase to track."""
        key = phrase.phrase.lower()
        if key not in self.entries:
            self.entries[key] = PracticeBoxEntry(phrase=phrase)
            self.target_phrases.append(phrase)
    
    def record_npc_usage(self, phrase: str):
        """Record that an NPC modeled this phrase."""
        key = phrase.lower()
        if key in self.entries:
            entry = self.entries[key]
            entry.times_heard += 1
            if entry.first_heard is None:
                entry.first_heard = time.time()
    
    def record_player_usage(self, phrase: str, correct: bool = True):
        """Record that the player used this phrase."""
        key = phrase.lower()
        if key in self.entries:
            entry = self.entries[key]
            entry.times_used += 1
            if correct:
                entry.correctly_used += 1
            if entry.first_used is None:
                entry.first_used = time.time()
    
    def check_player_text(self, text: str) -> List[str]:
        """Check player text for target phrases, return found phrases."""
        found = []
        text_lower = text.lower()
        
        for key, entry in self.entries.items():
            if key in text_lower:
                found.append(key)
                self.record_player_usage(key)
        
        return found
    
    def get_unused_phrases(self) -> List[SlangPhrase]:
        """Get phrases not yet used by player."""
        return [
            entry.phrase for entry in self.entries.values()
            if entry.times_used == 0
        ]
    
    def get_reminder(self) -> Optional[str]:
        """Get an occasional reminder about unused phrases."""
        unused = self.get_unused_phrases()
        if unused and random.random() < 0.3:  # 30% chance
            phrase = random.choice(unused)
            return f"Remember: '{phrase.phrase}' means {phrase.meaning}"
        return None
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of practice progress."""
        total = len(self.entries)
        mastered = sum(1 for e in self.entries.values() if e.status == "green")
        partial = sum(1 for e in self.entries.values() if e.status == "red")
        unused = total - mastered - partial
        
        return {
            'total_phrases': total,
            'mastered': mastered,
            'partial': partial,
            'unused': unused,
            'avg_mastery': np.mean([e.mastery for e in self.entries.values()]) if self.entries else 0,
            'entries': {k: {'status': e.status, 'mastery': e.mastery} for k, e in self.entries.items()}
        }
    
    def display(self) -> str:
        """Display the practice box as formatted text."""
        lines = ["=" * 50]
        lines.append("PRACTICE BOX - Target Vocabulary")
        lines.append("=" * 50)
        
        for entry in self.entries.values():
            status_icon = {"green": "🟢", "red": "🔴", "gray": "⚪"}[entry.status]
            lines.append(f"{status_icon} {entry.phrase.phrase}")
            lines.append(f"   Meaning: {entry.phrase.meaning}")
            lines.append(f"   Used: {entry.times_used}x | Heard: {entry.times_heard}x")
            lines.append("")
        
        return "\n".join(lines)


# ============================================================================
# DIALOGUE GENERATOR
# ============================================================================

class DialogueGenerator:
    """
    Generates NPC dialogue with faction-appropriate slang.
    
    Implements implicit recasting from the Game Master LLM paper:
    - NPCs naturally model target vocabulary in context
    - Pairs phrases with synonyms for meaning clarity
    - Adapts tone based on relationship and consciousness level
    """
    
    def __init__(self):
        self.dialogue_templates = self._build_templates()
    
    def _build_templates(self) -> Dict[Faction, Dict[DialogueTone, List[str]]]:
        """Build dialogue templates by faction and tone."""
        return {
            Faction.CORPO: {
                DialogueTone.HOSTILE: [
                    "You're making a grave error. The corporation doesn't forget.",
                    "I could have you {flatline}d with a single call. Think carefully.",
                    "Your assets are worthless to us. You're about to be {zeroed}.",
                ],
                DialogueTone.SUSPICIOUS: [
                    "State your business. I don't have time for {gonk}s.",
                    "Interesting proposal. But what's in it for the board?",
                    "Your intel better be {preem}, or this meeting is over.",
                ],
                DialogueTone.NEUTRAL: [
                    "The corporation is always looking for... opportunities.",
                    "We pay in {eddies}. No crypto, no favors. Clean transactions.",
                    "Our {ice} is military-grade. Don't even think about it.",
                ],
                DialogueTone.FRIENDLY: [
                    "You've proven useful. Perhaps there's room for advancement.",
                    "That's {preem} work. The executive board noticed.",
                    "Consider yourself an asset. A valuable one.",
                ],
                DialogueTone.ALLIED: [
                    "We protect our own. You're corporate now.",
                    "Need some {chrome}? We have the best rippers on retainer.",
                    "Time to {delta} - I've arranged transport.",
                ],
            },
            Faction.NOMAD: {
                DialogueTone.HOSTILE: [
                    "You're not welcome here, outsider. Leave now or face the clan.",
                    "The {wraith}s would love to meet you out on the highway.",
                    "We don't take kindly to your type. {Delta} before I make you.",
                ],
                DialogueTone.SUSPICIOUS: [
                    "City folk don't last long out here. What do you want?",
                    "I've seen your kind before. All talk, no {ride or die}.",
                    "My {output} says I shouldn't trust you. She's usually right.",
                ],
                DialogueTone.NEUTRAL: [
                    "The road is free. We just make sure it stays that way.",
                    "Need a {ripper}? I know one in Gutterline. Does clean work.",
                    "That's a {nova} ride you got. Custom, right?",
                ],
                DialogueTone.FRIENDLY: [
                    "You're alright, {choom}. Clan's starting to trust you.",
                    "Sit by the fire. The {dustie}s tell good stories.",
                    "My {choom} and I got your back. {Ride or die}.",
                ],
                DialogueTone.ALLIED: [
                    "You're family now, {choom}. Clan protects its own.",
                    "The open road awaits. Where do you want to go?",
                    "Any {scav} who touches you answers to the whole clan.",
                ],
            },
            Faction.STREET: {
                DialogueTone.HOSTILE: [
                    "Wrong neighborhood, outsider. The {zeroes} can't help you here.",
                    "You want to end up in a {scav}'s operating table?",
                    "Talk fast before my {solo} gets impatient.",
                ],
                DialogueTone.SUSPICIOUS: [
                    "Every {fixer} in the city knows who you are. Not impressed.",
                    "You running with the corps? Their {eddies} smell wrong.",
                    "Got a {netrunner} checking your background right now.",
                ],
                DialogueTone.NEUTRAL: [
                    "The {fixer} at Afterlife might have work for you.",
                    "Need to {jack in}? I know a place with clean ports.",
                    "Watch the {braindance}s around here. Some are bootleg - fry your brain.",
                ],
                DialogueTone.FRIENDLY: [
                    "You're starting to fit in. The streets accept you.",
                    "Best {solo}s drink at Afterlife. You'd fit right in.",
                    "My {input} says you're solid. That's high praise.",
                ],
                DialogueTone.ALLIED: [
                    "You're one of us now. The street never forgets its own.",
                    "Need chrome? I'll get you to the best {ripper} in the city.",
                    "{Jack in} anytime - my {netrunner} will back you up.",
                ],
            },
            Faction.NEUTRAL: {
                DialogueTone.NEUTRAL: [
                    "Times are hard. Everyone's just trying to survive.",
                    "Careful with the {BD}s - some of them leave scars.",
                    "Saw a {cyberpsycho} last week. MaxTac barely contained it.",
                ],
                DialogueTone.FRIENDLY: [
                    "You seem different from the others. In a good way.",
                    "Still got some {meat} left in you. That's rare these days.",
                    "Here's some advice: trust no one completely.",
                ],
            }
        }
    
    def generate(self,
                 npc: NPCPersonality,
                 state: DialogueState,
                 context: str = "",
                 target_phrases: List[str] = None) -> Tuple[str, List[str]]:
        """
        Generate dialogue for an NPC.
        
        Args:
            npc: NPC personality
            state: Current dialogue state
            context: Situational context
            target_phrases: Phrases to model (implicit recasting)
            
        Returns:
            (dialogue_text, phrases_modeled)
        """
        # Get templates for faction and tone
        faction_templates = self.dialogue_templates.get(npc.faction, {})
        tone_templates = faction_templates.get(state.tone, faction_templates.get(DialogueTone.NEUTRAL, []))
        
        if not tone_templates:
            return "...", []
        
        # Select template
        template = random.choice(tone_templates)
        
        # Fill in slang placeholders
        dialogue = template
        phrases_modeled = []
        
        for slang in FACTION_SLANG.get(npc.faction, []):
            placeholder = "{" + slang.phrase + "}"
            if placeholder in dialogue:
                dialogue = dialogue.replace(placeholder, slang.phrase)
                phrases_modeled.append(slang.phrase)
        
        # Maybe add extra phrase modeling (implicit recasting)
        if target_phrases and random.random() < 0.4:  # 40% chance
            available = [p for p in target_phrases if p not in phrases_modeled]
            if available:
                phrase = random.choice(available)
                slang_obj = self._find_slang(phrase, npc.faction)
                if slang_obj:
                    # Add contextual usage
                    addition = f" {slang_obj.example}"
                    if len(dialogue) + len(addition) < 300:
                        dialogue = dialogue + addition
                        phrases_modeled.append(phrase)
        
        return dialogue, phrases_modeled
    
    def _find_slang(self, phrase: str, faction: Faction) -> Optional[SlangPhrase]:
        """Find a slang phrase by name."""
        for slang in FACTION_SLANG.get(faction, []):
            if slang.phrase.lower() == phrase.lower():
                return slang
        # Check neutral as fallback
        for slang in FACTION_SLANG.get(Faction.NEUTRAL, []):
            if slang.phrase.lower() == phrase.lower():
                return slang
        return None


# ============================================================================
# CONSCIOUS DIALOGUE MANAGER
# ============================================================================

class ConsciousDialogueManager:
    """
    Main dialogue system integrating consciousness and LLM patterns.
    
    Features:
    - Consciousness-aware NPC responses (Phi affects coordination)
    - Practice Box for slang learning
    - Implicit recasting for vocabulary acquisition
    - Post-session feedback
    """
    
    def __init__(self, collective_manager = None):
        self.collective_manager = collective_manager
        self.generator = DialogueGenerator()
        
        # NPC data
        self.npcs: Dict[str, NPCPersonality] = {}
        self.dialogue_states: Dict[str, DialogueState] = {}
        
        # Practice tracking
        self.practice_box = PracticeBox()
        
        # Session tracking
        self.session_start: Optional[float] = None
        self.dialogue_history: List[Dict] = []
        self.faction_reputation: Dict[Faction, float] = {
            f: 0.0 for f in Faction
        }
        
        # Initialize default NPCs
        self._initialize_default_npcs()
        
        logger.info("🎭 Conscious Dialogue Manager initialized")
    
    def _initialize_default_npcs(self):
        """Create default NPCs matching the quantum game master."""
        default_npcs = [
            NPCPersonality(
                npc_id="corpo_leader",
                name="Director Vance",
                faction=Faction.CORPO,
                aggression=0.6,
                trust_default=0.2,
                verbosity=0.4,
                formality=0.9,
                favorite_slang=["preem", "eddies", "flatline"],
                topics_of_interest=["business", "power", "technology"],
            ),
            NPCPersonality(
                npc_id="corpo_analyst",
                name="Analyst Chen",
                faction=Faction.CORPO,
                aggression=0.2,
                trust_default=0.4,
                verbosity=0.7,
                formality=0.8,
                favorite_slang=["ice", "chrome", "preem"],
                topics_of_interest=["data", "security", "research"],
            ),
            NPCPersonality(
                npc_id="nomad_scout_1",
                name="Scout Raven",
                faction=Faction.NOMAD,
                aggression=0.4,
                trust_default=0.3,
                verbosity=0.5,
                formality=0.2,
                favorite_slang=["choom", "nova", "ride or die"],
                topics_of_interest=["roads", "freedom", "vehicles"],
            ),
            NPCPersonality(
                npc_id="nomad_runner",
                name="Runner Dust",
                faction=Faction.NOMAD,
                aggression=0.5,
                trust_default=0.35,
                verbosity=0.6,
                formality=0.1,
                favorite_slang=["dustie", "scav", "ripper"],
                topics_of_interest=["trade", "survival", "clan"],
            ),
            NPCPersonality(
                npc_id="street_gang_1",
                name="Zero",
                faction=Faction.STREET,
                aggression=0.7,
                trust_default=0.25,
                verbosity=0.5,
                formality=0.1,
                favorite_slang=["solo", "fixer", "jack in"],
                topics_of_interest=["jobs", "reputation", "territory"],
            ),
            NPCPersonality(
                npc_id="street_gang_2",
                name="Lyra",
                faction=Faction.STREET,
                aggression=0.3,
                trust_default=0.4,
                verbosity=0.7,
                formality=0.3,
                favorite_slang=["netrunner", "braindance", "input"],
                topics_of_interest=["net", "music", "art"],
            ),
        ]
        
        for npc in default_npcs:
            self.npcs[npc.npc_id] = npc
            self.dialogue_states[npc.npc_id] = DialogueState(
                npc_id=npc.npc_id,
                trust=npc.trust_default
            )
    
    def start_session(self, target_faction: Faction = None):
        """Start a dialogue session, select target phrases."""
        self.session_start = time.time()
        self.dialogue_history = []
        
        # Select 5 target phrases for practice
        if target_faction:
            phrases = FACTION_SLANG.get(target_faction, [])[:5]
        else:
            # Mix from all factions
            all_phrases = []
            for slang_list in FACTION_SLANG.values():
                all_phrases.extend(slang_list)
            phrases = random.sample(all_phrases, min(5, len(all_phrases)))
        
        self.practice_box = PracticeBox(phrases)
        
        logger.info(f"🎭 Dialogue session started with {len(phrases)} target phrases")
        return self.practice_box.display()
    
    def get_npc_response(self,
                         npc_id: str,
                         player_input: str,
                         context: Dict = None) -> Dict[str, Any]:
        """
        Generate an NPC response to player input.
        
        Args:
            npc_id: ID of the NPC
            player_input: What the player said
            context: Additional context (zone, mission, etc.)
            
        Returns:
            Response dict with dialogue, state changes, and metadata
        """
        npc = self.npcs.get(npc_id)
        if not npc:
            return {"error": f"Unknown NPC: {npc_id}"}
        
        state = self.dialogue_states.get(npc_id)
        if not state:
            state = DialogueState(npc_id=npc_id)
            self.dialogue_states[npc_id] = state
        
        # Check player input for slang usage
        phrases_used = self.practice_box.check_player_text(player_input)
        
        # Update rapport if player uses faction-appropriate slang
        if phrases_used:
            faction_phrases = [p.phrase for p in FACTION_SLANG.get(npc.faction, [])]
            appropriate = [p for p in phrases_used if p in faction_phrases]
            if appropriate:
                rapport_boost = 0.05 * len(appropriate)
                state.update_rapport(rapport_boost)
                state.slang_used_by_player.update(appropriate)
                logger.info(f"Player used faction slang: {appropriate} → +{rapport_boost:.2f} rapport")
        
        # Consciousness adjustment
        phi_modifier = 1.0
        if self.collective_manager and hasattr(self.collective_manager, 'conscious_collectives'):
            # Check if NPC is part of a high-Phi collective
            for coll in self.collective_manager.conscious_collectives:
                if npc_id in coll.members:
                    phi_modifier = 1.0 + coll.phi * 0.5  # Up to 50% boost
                    break
        
        # Determine tone based on trust, rapport, and context
        state.tone = self._determine_tone(state, context)
        
        # Generate dialogue
        target_phrases = [e.phrase.phrase for e in self.practice_box.entries.values() 
                        if e.times_heard < 2]  # Focus on under-exposed phrases
        
        dialogue, modeled = self.generator.generate(
            npc=npc,
            state=state,
            context=str(context) if context else "",
            target_phrases=target_phrases
        )
        
        # Record modeled phrases
        for phrase in modeled:
            self.practice_box.record_npc_usage(phrase)
            state.slang_modeled_by_npc.add(phrase)
        
        # Update state
        state.times_met += 1
        
        # Build response
        response = {
            'npc_id': npc_id,
            'npc_name': npc.name,
            'faction': npc.faction.value,
            'dialogue': dialogue,
            'tone': state.tone.value,
            'trust': state.trust,
            'rapport': state.rapport,
            'phrases_modeled': modeled,
            'phrases_player_used': phrases_used,
            'phi_modifier': phi_modifier,
            'reminder': self.practice_box.get_reminder()
        }
        
        # Log to history
        self.dialogue_history.append({
            'timestamp': time.time(),
            'npc_id': npc_id,
            'player_input': player_input,
            'response': response
        })
        
        return response
    
    def _determine_tone(self, state: DialogueState, context: Dict = None) -> DialogueTone:
        """Determine NPC tone based on relationship and context."""
        # Base on trust
        if state.trust >= 0.8:
            base_tone = DialogueTone.ALLIED
        elif state.trust >= 0.6:
            base_tone = DialogueTone.FRIENDLY
        elif state.trust >= 0.4:
            base_tone = DialogueTone.NEUTRAL
        elif state.trust >= 0.2:
            base_tone = DialogueTone.SUSPICIOUS
        else:
            base_tone = DialogueTone.HOSTILE
        
        # Modify by rapport
        if state.rapport < -0.5:
            # Negative rapport decreases tone
            tone_values = list(DialogueTone)
            current_idx = tone_values.index(base_tone)
            new_idx = max(0, current_idx - 1)
            return tone_values[new_idx]
        elif state.rapport > 0.5:
            # Positive rapport increases tone
            tone_values = list(DialogueTone)
            current_idx = tone_values.index(base_tone)
            new_idx = min(len(tone_values) - 1, current_idx + 1)
            return tone_values[new_idx]
        
        return base_tone
    
    def get_session_feedback(self) -> Dict[str, Any]:
        """
        Generate post-session feedback.
        
        Based on the multi-level formative feedback from the paper:
        1. General feedback (overview)
        2. Specific feedback (per-phrase analysis)
        3. Formative feedback (suggestions for improvement)
        """
        if not self.session_start:
            return {"error": "No active session"}
        
        duration = time.time() - self.session_start
        practice_summary = self.practice_box.get_summary()
        
        # Analyze dialogue history
        total_exchanges = len(self.dialogue_history)
        
        # Faction reputation changes
        reputation_changes = {}
        for entry in self.dialogue_history:
            faction = Faction(entry['response']['faction'])
            rapport = entry['response']['rapport']
            if faction not in reputation_changes:
                reputation_changes[faction] = []
            reputation_changes[faction].append(rapport)
        
        avg_reputation = {
            f.value: np.mean(vals) if vals else 0
            for f, vals in reputation_changes.items()
        }
        
        # Generate feedback
        feedback = {
            'session_duration': duration,
            'total_exchanges': total_exchanges,
            
            # 1. General feedback
            'general': {
                'phrases_mastered': practice_summary['mastered'],
                'phrases_partial': practice_summary['partial'],
                'phrases_unused': practice_summary['unused'],
                'avg_mastery': practice_summary['avg_mastery'],
            },
            
            # 2. Specific feedback (per phrase)
            'specific': {},
            
            # 3. Formative feedback
            'formative': [],
            
            # Reputation
            'reputation': avg_reputation
        }
        
        # Build specific feedback
        for phrase, entry_data in practice_summary['entries'].items():
            entry = self.practice_box.entries[phrase]
            feedback['specific'][phrase] = {
                'status': entry_data['status'],
                'mastery': entry_data['mastery'],
                'times_used': entry.times_used,
                'times_heard': entry.times_heard,
                'correctly_used': entry.correctly_used,
                'suggestion': self._get_phrase_suggestion(entry)
            }
        
        # Build formative feedback
        if practice_summary['unused'] > 0:
            feedback['formative'].append(
                f"Try using more faction-specific vocabulary. "
                f"You haven't practiced: {', '.join([e.phrase.phrase for e in self.practice_box.entries.values() if e.times_used == 0])}"
            )
        
        if practice_summary['avg_mastery'] >= 0.7:
            feedback['formative'].append(
                "Excellent vocabulary usage! You're starting to sound like a local."
            )
        elif practice_summary['avg_mastery'] >= 0.4:
            feedback['formative'].append(
                "Good progress! Keep using the phrases in context to build fluency."
            )
        else:
            feedback['formative'].append(
                "Listen to how NPCs use the vocabulary and try to mirror their usage."
            )
        
        return feedback
    
    def _get_phrase_suggestion(self, entry: PracticeBoxEntry) -> str:
        """Get improvement suggestion for a specific phrase."""
        if entry.times_used == 0:
            return f"Try using '{entry.phrase.phrase}' in your next conversation"
        elif entry.correctly_used < entry.times_used:
            return f"Review the correct usage: {entry.phrase.example}"
        elif entry.times_used < 2:
            return f"Use '{entry.phrase.phrase}' once more to reinforce learning"
        else:
            return "Great job! You've mastered this phrase."
    
    def display_practice_box(self) -> str:
        """Display current practice box status."""
        return self.practice_box.display()
    
    def get_faction_slang(self, faction: Faction) -> List[Dict]:
        """Get all slang for a faction."""
        return [s.to_dict() for s in FACTION_SLANG.get(faction, [])]


# ============================================================================
# DEMO
# ============================================================================

def demo_dialogue_system():
    """Demonstrate the conscious dialogue system."""
    print("=" * 70)
    print("CONSCIOUS DIALOGUE SYSTEM DEMO")
    print("Based on arXiv:2511.15504 - Game Master LLM")
    print("=" * 70)
    
    # Create manager
    manager = ConsciousDialogueManager()
    
    # Start session targeting Street faction
    print("\n1. STARTING SESSION (Street Faction)")
    print("-" * 50)
    print(manager.start_session(target_faction=Faction.STREET))
    
    # Simulate dialogue exchanges
    exchanges = [
        ("street_gang_1", "Hey, I'm looking for work."),
        ("street_gang_1", "I heard there's a fixer who might have a gig."),
        ("street_gang_2", "Lyra, can you help me jack in to their system?"),
        ("street_gang_1", "Zero, I need a solo for backup."),
    ]
    
    print("\n2. DIALOGUE EXCHANGES")
    print("-" * 50)
    
    for npc_id, player_input in exchanges:
        print(f"\nPLAYER: {player_input}")
        response = manager.get_npc_response(npc_id, player_input)
        
        print(f"{response['npc_name'].upper()}: {response['dialogue']}")
        print(f"  [Tone: {response['tone']} | Trust: {response['trust']:.2f} | Rapport: {response['rapport']:.2f}]")
        
        if response['phrases_modeled']:
            print(f"  [NPC modeled: {response['phrases_modeled']}]")
        if response['phrases_player_used']:
            print(f"  [Player used: {response['phrases_player_used']}]")
        if response['reminder']:
            print(f"  💡 {response['reminder']}")
    
    # Show practice box progress
    print("\n3. PRACTICE BOX STATUS")
    print("-" * 50)
    print(manager.display_practice_box())
    
    # Get session feedback
    print("\n4. SESSION FEEDBACK")
    print("-" * 50)
    feedback = manager.get_session_feedback()
    
    print(f"\nGeneral:")
    print(f"  Phrases mastered: {feedback['general']['phrases_mastered']}")
    print(f"  Phrases partial:  {feedback['general']['phrases_partial']}")
    print(f"  Average mastery:  {feedback['general']['avg_mastery']:.1%}")
    
    print(f"\nFormative Feedback:")
    for tip in feedback['formative']:
        print(f"  - {tip}")
    
    print(f"\nFaction Reputation:")
    for faction, rep in feedback['reputation'].items():
        print(f"  {faction}: {rep:.2f}")
    
    return manager


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    demo_dialogue_system()
