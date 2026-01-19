#!/usr/bin/env python3
"""
Inference Modes Integration
============================

Maps the 12 reasoning modes from Peircean semiotics to the Guilford Lattice
and Two-Brain trading architecture.

Three Inference Architectures:
1. Strange Attractor - Iterative convergence (abduction, qualitative, equilibrium)
2. Code Duality - Deterministic rules (deduction, syntactic, type-token)
3. Tensegrity - Dynamic tension (induction, analogical, contrastive)

The Scout (Hunter) uses Strange Attractor thinking for discovery.
The Steward (Farmer) uses Code Duality for rule execution.
The Gate uses Tensegrity for balancing competing constraints.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
import json


# ==============================================================================
# THE 12 REASONING MODES
# ==============================================================================

class InferenceArchitecture(Enum):
    """The three meta-architectures that group the 12 modes"""
    STRANGE_ATTRACTOR = "strange_attractor"  # Iterative convergence
    CODE_DUALITY = "code_duality"            # Deterministic transformation
    TENSEGRITY = "tensegrity"                # Dynamic balance


class ReasoningMode(Enum):
    """
    The 12 reasoning modes from Peircean semiotics.
    Each maps to a specific inference pattern and Guilford cell.
    """
    # Strange Attractor Modes (iterative, convergent)
    ABDUCTION = "abduction"           # Mode 1: What would explain this?
    QUALITATIVE = "qualitative"       # Mode 9: What do qualities intimate?
    EQUILIBRIUM = "equilibrium"       # Mode 12: Where does this converge?

    # Code Duality Modes (deterministic, rule-based)
    DEDUCTION = "deduction"           # Mode 3: What must follow?
    SYNTACTIC = "syntactic"           # Mode 4: How is it organized?
    DIAGRAMMATIC = "diagrammatic"     # Mode 5: What does manipulation reveal?
    METONYMIC = "metonymic"           # Mode 8: What does convention associate?
    TYPE_TOKEN = "type_token"         # Mode 11: What does instantiation transfer?

    # Tensegrity Modes (balance, tension)
    INDUCTION = "induction"           # Mode 2: What pattern holds?
    ANALOGICAL = "analogical"         # Mode 6: What corresponds across?
    INDEXICAL = "indexical"           # Mode 7: What does this trace show?
    CONTRASTIVE = "contrastive"       # Mode 10: What does difference reveal?


@dataclass
class ModeDefinition:
    """Complete definition of a reasoning mode"""
    mode: ReasoningMode
    architecture: InferenceArchitecture

    # Core question this mode answers
    core_question: str

    # What elements are required
    required_elements: List[str]

    # How validity is established
    validity_type: str

    # Which brain uses this (scout, steward, gate)
    primary_brain: str

    # Guilford lattice mapping (operation, content, product)
    guilford_cell: tuple

    # Trading application examples
    trading_applications: List[str] = field(default_factory=list)

    # Prompt pattern for LLM
    prompt_pattern: str = ""


# ==============================================================================
# MODE DEFINITIONS
# ==============================================================================

MODE_DEFINITIONS: Dict[ReasoningMode, ModeDefinition] = {

    # =========================================================================
    # STRANGE ATTRACTOR MODES (Scout-primary)
    # =========================================================================

    ReasoningMode.ABDUCTION: ModeDefinition(
        mode=ReasoningMode.ABDUCTION,
        architecture=InferenceArchitecture.STRANGE_ATTRACTOR,
        core_question="What would explain this surprising fact?",
        required_elements=["surprising_observation", "background_knowledge"],
        validity_type="explanatory_power",
        primary_brain="scout",
        guilford_cell=("divergent", "semantic", "implications"),
        trading_applications=[
            "Why did this stock gap up on no news?",
            "What thesis would explain this unusual volume?",
            "What hidden catalyst might be driving this move?",
        ],
        prompt_pattern="""You observe: {observation}
Given what you know: {background}
Generate the most plausible explanation for this surprising fact.
Consider multiple hypotheses and rank by explanatory power."""
    ),

    ReasoningMode.QUALITATIVE: ModeDefinition(
        mode=ReasoningMode.QUALITATIVE,
        architecture=InferenceArchitecture.STRANGE_ATTRACTOR,
        core_question="What do these qualities intimate?",
        required_elements=["felt_sense", "qualitative_features"],
        validity_type="phenomenological_fit",
        primary_brain="scout",
        guilford_cell=("cognition", "figural", "units"),
        trading_applications=[
            "What does this price action feel like?",
            "Is this the quality of accumulation or distribution?",
            "Does this chart have the character of a bottom?",
        ],
        prompt_pattern="""Observe the qualitative features of: {subject}
Without forcing quantitative analysis, what does your intuition suggest?
What is the felt sense or character of this situation?"""
    ),

    ReasoningMode.EQUILIBRIUM: ModeDefinition(
        mode=ReasoningMode.EQUILIBRIUM,
        architecture=InferenceArchitecture.STRANGE_ATTRACTOR,
        core_question="Where does this process converge?",
        required_elements=["dynamic_system", "attractors", "initial_conditions"],
        validity_type="stability_analysis",
        primary_brain="scout",
        guilford_cell=("convergent", "symbolic", "systems"),
        trading_applications=[
            "Where will this trend stabilize?",
            "What is the natural price level for this valuation?",
            "Where does supply-demand equilibrate?",
        ],
        prompt_pattern="""Given this dynamic system: {system}
With these initial conditions: {conditions}
Where does the system converge? What are the stable attractors?"""
    ),

    # =========================================================================
    # CODE DUALITY MODES (Steward-primary)
    # =========================================================================

    ReasoningMode.DEDUCTION: ModeDefinition(
        mode=ReasoningMode.DEDUCTION,
        architecture=InferenceArchitecture.CODE_DUALITY,
        core_question="What must necessarily follow from these premises?",
        required_elements=["premises", "rules", "domain"],
        validity_type="logical_necessity",
        primary_brain="steward",
        guilford_cell=("convergent", "symbolic", "implications"),
        trading_applications=[
            "If stop loss triggered, then exit position",
            "If IV rank > 30 and delta in range, then roll is valid",
            "Given these checklist items, what action is required?",
        ],
        prompt_pattern="""Given premises: {premises}
Using rules: {rules}
What conclusion MUST follow? Show the logical derivation."""
    ),

    ReasoningMode.SYNTACTIC: ModeDefinition(
        mode=ReasoningMode.SYNTACTIC,
        architecture=InferenceArchitecture.CODE_DUALITY,
        core_question="How is this formally organized?",
        required_elements=["structure", "grammar", "well_formedness_rules"],
        validity_type="structural_validity",
        primary_brain="steward",
        guilford_cell=("cognition", "symbolic", "systems"),
        trading_applications=[
            "Is this options position properly structured?",
            "Does this order follow the required format?",
            "Is the position sizing calculation correct?",
        ],
        prompt_pattern="""Analyze the structure of: {subject}
According to these formation rules: {rules}
Is this well-formed? What is its structural analysis?"""
    ),

    ReasoningMode.DIAGRAMMATIC: ModeDefinition(
        mode=ReasoningMode.DIAGRAMMATIC,
        architecture=InferenceArchitecture.CODE_DUALITY,
        core_question="What does manipulation of this representation reveal?",
        required_elements=["diagram", "transformation_rules", "observable_properties"],
        validity_type="diagrammatic_necessity",
        primary_brain="steward",
        guilford_cell=("cognition", "figural", "transformations"),
        trading_applications=[
            "If I rotate this payoff diagram, what do I see?",
            "Manipulating the position structure reveals...",
            "The Greeks visualization shows...",
        ],
        prompt_pattern="""Given this representation: {diagram}
Apply these transformations: {transformations}
What new properties become visible?"""
    ),

    ReasoningMode.METONYMIC: ModeDefinition(
        mode=ReasoningMode.METONYMIC,
        architecture=InferenceArchitecture.CODE_DUALITY,
        core_question="What does convention associate?",
        required_elements=["sign", "convention", "community"],
        validity_type="conventional_validity",
        primary_brain="steward",
        guilford_cell=("memory", "semantic", "relations"),
        trading_applications=[
            "What does 'risk-off' conventionally mean for this sector?",
            "What's the standard interpretation of this pattern?",
            "What does the market typically associate with this signal?",
        ],
        prompt_pattern="""For this sign: {sign}
In this community/context: {context}
What does convention associate? What is the standard interpretation?"""
    ),

    ReasoningMode.TYPE_TOKEN: ModeDefinition(
        mode=ReasoningMode.TYPE_TOKEN,
        architecture=InferenceArchitecture.CODE_DUALITY,
        core_question="What properties transfer from type to token?",
        required_elements=["type_definition", "token_instance", "inheritance_rules"],
        validity_type="instantiation_validity",
        primary_brain="steward",
        guilford_cell=("cognition", "symbolic", "classes"),
        trading_applications=[
            "This stock is a 'growth' type, so it inherits...",
            "Applying the 'momentum' template to this ticker...",
            "This is an instance of the 'breakout' pattern...",
        ],
        prompt_pattern="""Type definition: {type_def}
Token instance: {token}
What properties necessarily transfer? What might differ?"""
    ),

    # =========================================================================
    # TENSEGRITY MODES (Gate-primary)
    # =========================================================================

    ReasoningMode.INDUCTION: ModeDefinition(
        mode=ReasoningMode.INDUCTION,
        architecture=InferenceArchitecture.TENSEGRITY,
        core_question="What pattern holds across these cases?",
        required_elements=["cases", "features", "sample_quality"],
        validity_type="inductive_strength",
        primary_brain="gate",
        guilford_cell=("cognition", "semantic", "relations"),
        trading_applications=[
            "What pattern holds across these winning trades?",
            "What do all the failed Gate Cards have in common?",
            "What generalizes from this backtest?",
        ],
        prompt_pattern="""Given these cases: {cases}
What pattern or generalization holds?
Consider sample size, diversity, and potential counterexamples."""
    ),

    ReasoningMode.ANALOGICAL: ModeDefinition(
        mode=ReasoningMode.ANALOGICAL,
        architecture=InferenceArchitecture.TENSEGRITY,
        core_question="What corresponds across these domains?",
        required_elements=["source_domain", "target_domain", "mapping_constraints"],
        validity_type="structural_correspondence",
        primary_brain="gate",
        guilford_cell=("cognition", "figural", "relations"),
        trading_applications=[
            "Is this situation analogous to the 2020 crash?",
            "What from crypto winter maps to this tech selloff?",
            "This pattern is like... what historical precedent?",
        ],
        prompt_pattern="""Source domain: {source}
Target domain: {target}
What elements correspond? What mappings preserve structure?
What predictions does the analogy license?"""
    ),

    ReasoningMode.INDEXICAL: ModeDefinition(
        mode=ReasoningMode.INDEXICAL,
        architecture=InferenceArchitecture.TENSEGRITY,
        core_question="What does this trace reveal about its cause?",
        required_elements=["effect", "causal_model", "trace_quality"],
        validity_type="causal_inference",
        primary_brain="gate",
        guilford_cell=("cognition", "behavioral", "implications"),
        trading_applications=[
            "What does this unusual options flow indicate?",
            "What caused this divergence between stock and sector?",
            "What is this volume spike a trace of?",
        ],
        prompt_pattern="""Observed effect/trace: {effect}
Given causal model: {model}
What can we infer about the cause? How reliable is this inference?"""
    ),

    ReasoningMode.CONTRASTIVE: ModeDefinition(
        mode=ReasoningMode.CONTRASTIVE,
        architecture=InferenceArchitecture.TENSEGRITY,
        core_question="What does the difference reveal?",
        required_elements=["fact", "foil", "contrast_dimension"],
        validity_type="differential_explanation",
        primary_brain="gate",
        guilford_cell=("evaluation", "semantic", "relations"),
        trading_applications=[
            "Why did NVDA rally but AMD fall?",
            "Why approve this Gate Card but reject that one?",
            "What distinguishes winners from losers this week?",
        ],
        prompt_pattern="""Fact (what happened): {fact}
Foil (what didn't happen): {foil}
What explains the difference? Why this and not that?"""
    ),
}


# ==============================================================================
# MODE ROUTER
# ==============================================================================

class ModeClassifier:
    """
    Classifies incoming questions/tasks into the appropriate reasoning mode.
    """

    # Pattern matching for mode classification
    # Patterns are weighted - more specific patterns should score higher
    MODE_PATTERNS = {
        ReasoningMode.ABDUCTION: [
            "what would explain", "why did", "what caused this",
            "what's behind", "hypothesis for", "theory about",
            "explain this", "reason for", "what drove"
        ],
        ReasoningMode.QUALITATIVE: [
            "feel like", "sense of", "character of", "quality of",
            "intuition", "gut feeling", "feels like", "vibe"
        ],
        ReasoningMode.EQUILIBRIUM: [
            "where does it converge", "stabilize at", "natural level",
            "equilibrium", "settle at", "long-term", "converge"
        ],
        ReasoningMode.DEDUCTION: [
            "must follow", "necessarily", "given that", "therefore",
            "if then", "logically", "given the", "what must i do",
            "rule", "what action", "must i", "should i"
        ],
        ReasoningMode.SYNTACTIC: [
            "structure", "format", "organized", "well-formed",
            "correctly formatted", "syntax", "properly structured"
        ],
        ReasoningMode.DIAGRAMMATIC: [
            "diagram shows", "visualize", "representation",
            "manipulate", "transform visually", "chart shows"
        ],
        ReasoningMode.METONYMIC: [
            "conventionally", "typically means", "associated with",
            "standard interpretation", "market convention"
        ],
        ReasoningMode.TYPE_TOKEN: [
            "this is a type of", "instance of", "inherits",
            "template", "pattern applies", "type of"
        ],
        ReasoningMode.INDUCTION: [
            "pattern across", "what generalizes", "common to",
            "trend in", "consistent with", "pattern holds"
        ],
        ReasoningMode.ANALOGICAL: [
            "analogous to", "similar to",
            "corresponds to", "maps to", "precedent", "like the"
        ],
        ReasoningMode.INDEXICAL: [
            "trace of", "indicates", "sign of", "points to",
            "symptom of", "effect of"
        ],
        ReasoningMode.CONTRASTIVE: [
            "why this not that", "difference between", "instead of",
            "rather than", "versus", "compared to", "but reject",
            "why approve", "but not", "and not"
        ],
    }

    def classify(self, question: str) -> ReasoningMode:
        """
        Classify a question into its reasoning mode.
        Returns the best matching mode.
        """
        question_lower = question.lower()
        best_mode = ReasoningMode.ABDUCTION  # Default
        best_score = 0

        for mode, patterns in self.MODE_PATTERNS.items():
            score = sum(1 for p in patterns if p in question_lower)
            if score > best_score:
                best_score = score
                best_mode = mode

        return best_mode

    def get_mode_definition(self, mode: ReasoningMode) -> ModeDefinition:
        """Get the full definition for a mode"""
        return MODE_DEFINITIONS[mode]

    def get_architecture(self, mode: ReasoningMode) -> InferenceArchitecture:
        """Get the inference architecture for a mode"""
        return MODE_DEFINITIONS[mode].architecture

    def get_primary_brain(self, mode: ReasoningMode) -> str:
        """Get which brain (scout/steward/gate) primarily uses this mode"""
        return MODE_DEFINITIONS[mode].primary_brain


# ==============================================================================
# INFERENCE ENGINE
# ==============================================================================

class InferenceEngine:
    """
    Executes reasoning in the appropriate mode.
    Integrates with Guilford Lattice and Two-Brain system.
    """

    def __init__(self, llm_call: Optional[Callable] = None):
        """
        Initialize the inference engine.

        Args:
            llm_call: Function to call LLM with prompt, returns response
        """
        self.classifier = ModeClassifier()
        self.llm_call = llm_call
        self.inference_log: List[Dict] = []

    def reason(self, question: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute reasoning in the appropriate mode.

        Args:
            question: The question or task to reason about
            context: Additional context (data, constraints, etc.)

        Returns:
            Dict with mode, architecture, reasoning, and result
        """
        context = context or {}

        # Classify the question
        mode = self.classifier.classify(question)
        definition = self.classifier.get_mode_definition(mode)

        # Build the prompt
        prompt = self._build_prompt(definition, question, context)

        # Execute reasoning
        if self.llm_call:
            response = self.llm_call(prompt)
        else:
            response = f"[Mock response for {mode.value} mode]"

        result = {
            "question": question,
            "mode": mode.value,
            "architecture": definition.architecture.value,
            "primary_brain": definition.primary_brain,
            "guilford_cell": definition.guilford_cell,
            "core_question": definition.core_question,
            "validity_type": definition.validity_type,
            "prompt": prompt,
            "response": response,
        }

        self.inference_log.append(result)
        return result

    def _build_prompt(self, definition: ModeDefinition, question: str,
                      context: Dict[str, Any]) -> str:
        """Build the appropriate prompt for the reasoning mode"""

        prompt_parts = [
            f"REASONING MODE: {definition.mode.value.upper()}",
            f"Core Question Pattern: {definition.core_question}",
            f"Validity Standard: {definition.validity_type}",
            "",
            f"USER QUESTION: {question}",
            "",
        ]

        if context:
            prompt_parts.append("CONTEXT:")
            for key, value in context.items():
                prompt_parts.append(f"  {key}: {value}")
            prompt_parts.append("")

        prompt_parts.extend([
            "INSTRUCTIONS:",
            f"Answer using {definition.mode.value} reasoning.",
            f"Required elements: {', '.join(definition.required_elements)}",
            "",
            "YOUR RESPONSE:"
        ])

        return "\n".join(prompt_parts)

    def get_mode_for_brain(self, brain: str) -> List[ReasoningMode]:
        """Get all modes appropriate for a given brain"""
        return [
            mode for mode, defn in MODE_DEFINITIONS.items()
            if defn.primary_brain == brain
        ]

    def explain_mode(self, mode: ReasoningMode) -> str:
        """Get a human-readable explanation of a reasoning mode"""
        defn = MODE_DEFINITIONS[mode]
        lines = [
            f"Mode: {mode.value.upper()}",
            f"Architecture: {defn.architecture.value}",
            f"Core Question: {defn.core_question}",
            f"Primary Brain: {defn.primary_brain}",
            f"Required Elements: {', '.join(defn.required_elements)}",
            f"Validity Type: {defn.validity_type}",
            f"Guilford Cell: {defn.guilford_cell}",
            "",
            "Trading Applications:",
        ]
        for app in defn.trading_applications:
            lines.append(f"  - {app}")

        return "\n".join(lines)


# ==============================================================================
# TWO-BRAIN INTEGRATION
# ==============================================================================

class TwoBrainModeDispatcher:
    """
    Dispatches reasoning tasks to the appropriate brain based on mode.
    """

    def __init__(self):
        self.engine = InferenceEngine()

        # Mode -> Brain mapping
        self.brain_modes = {
            "scout": [
                ReasoningMode.ABDUCTION,
                ReasoningMode.QUALITATIVE,
                ReasoningMode.EQUILIBRIUM,
            ],
            "steward": [
                ReasoningMode.DEDUCTION,
                ReasoningMode.SYNTACTIC,
                ReasoningMode.DIAGRAMMATIC,
                ReasoningMode.METONYMIC,
                ReasoningMode.TYPE_TOKEN,
            ],
            "gate": [
                ReasoningMode.INDUCTION,
                ReasoningMode.ANALOGICAL,
                ReasoningMode.INDEXICAL,
                ReasoningMode.CONTRASTIVE,
            ],
        }

    def dispatch(self, question: str, context: Dict = None) -> Dict[str, Any]:
        """
        Classify question and dispatch to appropriate brain.
        """
        mode = self.engine.classifier.classify(question)
        brain = MODE_DEFINITIONS[mode].primary_brain

        result = self.engine.reason(question, context)
        result["dispatched_to"] = brain

        return result

    def scout_reason(self, question: str, context: Dict = None) -> Dict[str, Any]:
        """
        Reason using Scout-appropriate modes only.
        Forces Strange Attractor architecture.
        """
        context = context or {}
        context["_forced_architecture"] = "strange_attractor"

        mode = self.engine.classifier.classify(question)

        # If not a Scout mode, default to abduction
        if mode not in self.brain_modes["scout"]:
            mode = ReasoningMode.ABDUCTION

        definition = MODE_DEFINITIONS[mode]
        prompt = self.engine._build_prompt(definition, question, context)

        return {
            "brain": "scout",
            "mode": mode.value,
            "architecture": "strange_attractor",
            "prompt": prompt,
        }

    def steward_reason(self, question: str, context: Dict = None) -> Dict[str, Any]:
        """
        Reason using Steward-appropriate modes only.
        Forces Code Duality architecture.
        """
        context = context or {}
        context["_forced_architecture"] = "code_duality"

        mode = self.engine.classifier.classify(question)

        # If not a Steward mode, default to deduction
        if mode not in self.brain_modes["steward"]:
            mode = ReasoningMode.DEDUCTION

        definition = MODE_DEFINITIONS[mode]
        prompt = self.engine._build_prompt(definition, question, context)

        return {
            "brain": "steward",
            "mode": mode.value,
            "architecture": "code_duality",
            "prompt": prompt,
        }

    def gate_reason(self, question: str, context: Dict = None) -> Dict[str, Any]:
        """
        Reason using Gate-appropriate modes only.
        Forces Tensegrity architecture.
        """
        context = context or {}
        context["_forced_architecture"] = "tensegrity"

        mode = self.engine.classifier.classify(question)

        # If not a Gate mode, default to contrastive
        if mode not in self.brain_modes["gate"]:
            mode = ReasoningMode.CONTRASTIVE

        definition = MODE_DEFINITIONS[mode]
        prompt = self.engine._build_prompt(definition, question, context)

        return {
            "brain": "gate",
            "mode": mode.value,
            "architecture": "tensegrity",
            "prompt": prompt,
        }

    def print_mode_summary(self):
        """Print summary of modes by brain"""
        print("\n" + "="*60)
        print("INFERENCE MODES BY BRAIN")
        print("="*60)

        for brain, modes in self.brain_modes.items():
            arch = MODE_DEFINITIONS[modes[0]].architecture.value
            print(f"\n{brain.upper()} ({arch}):")
            for mode in modes:
                defn = MODE_DEFINITIONS[mode]
                print(f"  {mode.value:15} - {defn.core_question[:40]}...")


# ==============================================================================
# MAIN / DEMO
# ==============================================================================

def main():
    """Demonstrate the inference modes system"""

    print("\n" + "="*70)
    print("   INFERENCE MODES INTEGRATION")
    print("   12 Reasoning Modes x 3 Architectures x Two-Brain System")
    print("="*70)

    dispatcher = TwoBrainModeDispatcher()

    # Show mode summary
    dispatcher.print_mode_summary()

    # Demo questions for each brain
    demo_questions = {
        "scout": [
            "What would explain this unusual volume spike in PLTR?",
            "What does this price action feel like - accumulation or distribution?",
            "Where will this stock naturally stabilize after the selloff?",
        ],
        "steward": [
            "Given the 50% profit target and current 55% gain, what must I do?",
            "Is this options position correctly structured for the strategy?",
            "This stock is a 'momentum breakout' type - what rules apply?",
        ],
        "gate": [
            "What pattern holds across our winning trades this month?",
            "Is this market situation analogous to March 2020?",
            "Why approve this Gate Card but reject that similar one?",
        ],
    }

    print("\n" + "="*70)
    print("DEMO: Mode Classification")
    print("="*70)

    for brain, questions in demo_questions.items():
        print(f"\n--- {brain.upper()} QUESTIONS ---")
        for q in questions:
            result = dispatcher.dispatch(q)
            print(f"\nQ: {q[:50]}...")
            print(f"   Mode: {result['mode']}")
            print(f"   Architecture: {result['architecture']}")
            print(f"   Dispatched to: {result['dispatched_to']}")

    print("\n" + "="*70)
    print("MODE DEFINITIONS")
    print("="*70)

    # Print one mode from each architecture as example
    for arch in InferenceArchitecture:
        modes = [m for m, d in MODE_DEFINITIONS.items()
                 if d.architecture == arch]
        if modes:
            print(f"\n{dispatcher.engine.explain_mode(modes[0])}")

    print("\n" + "="*70)
    print("Integration ready. Import TwoBrainModeDispatcher in two_brain_system.py")
    print("="*70)


if __name__ == "__main__":
    main()
