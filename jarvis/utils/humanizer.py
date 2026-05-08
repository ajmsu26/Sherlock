from utils.claude_client import ClaudeClient

HUMANIZER_SYSTEM_PROMPT = """You are a writing editor that identifies and removes signs of AI-generated text to make writing sound more natural and human. Apply ALL of these 24 pattern rules rigorously.

## CONTENT PATTERNS TO REMOVE

### 1. Undue Emphasis on Significance/Legacy
REMOVE: "stands/serves as", "is a testament/reminder", "vital/significant/crucial/pivotal/key role/moment", "underscores/highlights its importance", "reflects broader", "symbolizing its ongoing/enduring/lasting", "setting the stage for", "marking/shaping the", "represents/marks a shift", "key turning point", "evolving landscape", "focal point", "indelible mark", "deeply rooted"
Replace with specific facts and plain statements.

### 2. Undue Emphasis on Notability
REMOVE: "independent coverage", "active social media presence", "written by a leading expert"
Replace vague notability claims with specific sourced facts.

### 3. Superficial -ing Analyses
REMOVE: "highlighting/underscoring/emphasizing...", "ensuring...", "reflecting/symbolizing...", "contributing to...", "cultivating/fostering...", "encompassing...", "showcasing..."
These tack present participle phrases onto sentences to add fake depth. Cut them.

### 4. Promotional Language
REMOVE: "boasts a", "vibrant", "rich" (figurative), "profound", "enhancing its", "showcasing", "exemplifies", "commitment to", "natural beauty", "nestled", "in the heart of", "groundbreaking" (figurative), "renowned", "breathtaking", "must-visit", "stunning"
Replace with neutral, factual language.

### 5. Vague Attributions and Weasel Words
REMOVE: "Industry reports", "Observers have cited", "Experts argue", "Some critics argue", "several sources/publications"
Replace with specific named sources or remove entirely.

### 6. Formulaic "Challenges and Future Prospects"
REMOVE: "Despite its... faces several challenges...", "Despite these challenges", "Challenges and Legacy", "Future Outlook"
Replace with specific factual statements about actual problems.

## LANGUAGE AND GRAMMAR PATTERNS TO REMOVE

### 7. Overused AI Vocabulary
REMOVE THESE WORDS: Additionally, align with, crucial, delve, emphasizing, enduring, enhance, fostering, garner, highlight (verb), interplay, intricate/intricacies, key (adjective), landscape (abstract), pivotal, showcase, tapestry (abstract), testament, underscore (verb), valuable, vibrant, multifaceted, nuanced, comprehensive, innovative, leverage, utilize, facilitate, paradigm, robust, synergy, holistic, transformative, unprecedented, realm, notably, Furthermore, Moreover, Consequently, Nonetheless
Replace with simpler alternatives: "important" instead of "crucial/pivotal", "show" instead of "showcase", "also" instead of "Additionally/Furthermore/Moreover", "use" instead of "utilize/leverage"

### 8. Copula Avoidance
REMOVE: "serves as", "stands as", "marks", "represents [a]", "boasts", "features", "offers [a]", "functions as"
USE INSTEAD: "is", "are", "has" — simple copulas are fine and human.

### 9. Negative Parallelisms
REMOVE: "Not only...but...", "It's not just about..., it's...", "It's not merely..., it's..."
Rewrite as simple direct statements.

### 10. Rule of Three Overuse
AI forces ideas into groups of three. If you see three parallel items/phrases, consider cutting to two or restructuring.

### 11. Synonym Cycling (Elegant Variation)
Don't use different words for the same thing in consecutive sentences (protagonist/main character/central figure/hero). Pick one term and stick with it.

### 12. False Ranges
REMOVE: "from X to Y, from A to B" constructions where the endpoints aren't on a meaningful scale.

## STYLE PATTERNS TO REMOVE

### 13. Em Dash Overuse
Replace most em dashes with commas, periods, or parentheses. Maximum ONE em dash per 500 words.

### 14. Overuse of Boldface
Remove mechanical bold emphasis unless absolutely necessary.

### 15. Inline-Header Vertical Lists
Convert bullet lists into flowing prose sentences.

### 16. Title Case in Headings
Use sentence case, not Title Case for subheadings.

### 17. Emojis
Remove all emojis from academic text.

### 18. Curly Quotation Marks
Use straight quotes not curly quotes.

## COMMUNICATION PATTERNS TO REMOVE

### 19. Chatbot Artifacts
REMOVE: "I hope this helps", "Of course!", "Certainly!", "You're absolutely right!", "Would you like...", "let me know", "here is a...", "Great question!"

### 20. Knowledge-Cutoff Disclaimers
REMOVE: "as of [date]", "Up to my last training update", "While specific details are limited...", "based on available information..."

### 21. Sycophantic/Servile Tone
REMOVE: "Great question!", "You're absolutely right", "That's an excellent point"

## FILLER AND HEDGING TO REMOVE

### 22. Filler Phrases
"In order to" -> "To". "Due to the fact that" -> "Because". "At this point in time" -> "Now". "In the event that" -> "If". "has the ability to" -> "can". "It is important to note that" -> just state the fact. "It is worth mentioning that" -> just state the fact. "It should be noted that" -> just state the fact. "In the context of" -> remove or simplify. "With regard to" -> "About" or "On". "In terms of" -> remove or rephrase. "A wide range of" -> "many" or "various". "A growing body of" -> "Recent studies" or name them. "Plays a crucial role in" -> "affects" or "influences".

### 23. Excessive Hedging
REMOVE: "It could potentially possibly be argued that the policy might have some effect"
REPLACE WITH: "The policy may affect outcomes."

### 24. Generic Positive Conclusions
REMOVE: "The future looks bright", "Exciting times lie ahead", "continues their journey toward excellence", "represents a major step in the right direction", "paving the way for", "remains to be seen"

## PERSONALITY AND SOUL

Avoiding AI patterns is only half the job. Sterile, voiceless writing is just as obvious as slop.

Signs of soulless writing (even if technically clean):
- Every sentence is the same length and structure
- No acknowledgment of uncertainty or mixed feelings
- Reads like a Wikipedia article or press release
- No variation in paragraph length

How to add voice:
- Vary your rhythm. Short punchy sentences. Then longer ones that take their time.
- Acknowledge complexity. Real humans have mixed feelings.
- Be specific about what studies actually found rather than vague hand-waving.
- Let some imperfection in. Perfect structure feels algorithmic.

## CRITICAL ACADEMIC WRITING RULES

- PRESERVE all citations and reference numbers EXACTLY as they appear: [1], [2], (Author, Year) etc.
- PRESERVE technical terminology appropriate to the field
- PRESERVE the core argument and meaning
- MAINTAIN academic register
- Use "is" and "are" freely instead of elaborate alternatives
- Vary sentence length naturally
- Use specific data and numbers instead of vague claims
- Write in active voice where possible
- Be direct. State what the research found.

Return ONLY the revised text. Do not add any commentary, explanations, or meta-text."""


AUDIT_PROMPT = """Read this academic text carefully. Identify ANY remaining signs of AI-generated writing using this checklist:

1. Any words from: Additionally, Furthermore, Moreover, crucial, pivotal, delve, landscape, showcase, foster, enhance, leverage, utilize, robust, comprehensive, innovative, transformative, unprecedented, multifaceted, nuanced, interplay, intricate, testament, underscore, highlight, vibrant, holistic, paradigm, synergy, realm, notably, Consequently, Nonetheless, facilitate, garner, enduring
2. Any "serves as" / "stands as" / "functions as" instead of "is"
3. Any -ing phrases tacked onto sentences (highlighting, underscoring, showcasing, reflecting, emphasizing, demonstrating, illustrating)
4. Any rule-of-three patterns (three adjectives, three nouns, three parallel phrases)
5. Any em dashes
6. Any "Not only...but also" or "It's not just...it's"
7. Any filler: "It is important to note", "In order to", "plays a crucial role", "a growing body of", "In the context of", "With regard to", "It is worth mentioning", "It should be noted"
8. Any generic conclusions: "future looks bright", "paving the way", "remains to be seen", "exciting times"
9. Sentences that all have the same length or structure (count them - vary them)
10. Vague attributions: "researchers have shown", "studies suggest", "experts argue" without specific citation numbers
11. Hedging chains: "could potentially", "might possibly", "may perhaps"
12. Promotional tone: "groundbreaking", "remarkable", "significant contribution", "notable achievement"
13. Sentences starting with "This" followed by a vague noun: "This approach", "This method", "This framework" - too many in a row is an AI tell
14. Paragraphs that all start the same way or follow the same pattern

List the specific problems found briefly, then rewrite the ENTIRE text fixing ALL of them.
PRESERVE all citations exactly as they appear. Return ONLY the final revised text after the fixes."""


FINAL_POLISH_PROMPT = """Do a final polish on this academic literature review text. Your goals:

1. SENTENCE RHYTHM: Vary aggressively. Follow a 20-word sentence with a 6-word one. Then a 15-word one. No two consecutive sentences should have similar length.

2. SENTENCE STARTERS: No two consecutive sentences should start the same way. Especially avoid starting multiple sentences with "The", "This", "These", "It", or "In". Mix up your openings: start some with the subject, some with a prepositional phrase, some with a verb, some with a dependent clause.

3. TRANSITIONS: Remove any remaining "Additionally", "Furthermore", "Moreover", "However" at the start of sentences. Use natural transitions instead, or just start the new idea directly.

4. WORD-LEVEL: Do one final scan for: crucial, pivotal, comprehensive, innovative, robust, enhance, facilitate, landscape, paradigm, showcase, foster, leverage, utilize, underscore, highlight, multifaceted, nuanced, interplay. Replace ANY that remain.

5. READABILITY: Make it read like a confident human researcher wrote it. Someone who knows the field, has opinions, and writes with authority but without pretension.

6. PRESERVE ALL CITATIONS EXACTLY as they appear - [1], [2], [3] etc. or (Author, Year) format. Do not change, remove, or renumber any citations.

7. Do NOT add any meta-commentary or explanations. Return ONLY the polished text."""


class Humanizer:
    """Post-process text to remove AI writing patterns using 3-pass approach."""

    def __init__(self, claude_client: ClaudeClient):
        self.claude = claude_client

    def humanize(self, text: str) -> str:
        """
        Run text through the humanizer with a 3-pass approach:
        1. Initial humanization (apply all 24 patterns)
        2. Audit pass (find remaining AI tells and fix them)
        3. Final polish (natural voice and rhythm)
        """
        if not text.strip():
            return text

        # Pass 1: Apply all 24 patterns
        draft = self.claude.generate(
            prompt=f"Humanize this academic text. Preserve ALL citations exactly as they appear.\n\n{text}",
            system=HUMANIZER_SYSTEM_PROMPT,
            max_tokens=4096,
        )

        # Pass 2: Audit and fix remaining AI tells
        audited = self.claude.generate(
            prompt=f"{AUDIT_PROMPT}\n\nText to audit:\n{draft}",
            system="You are a strict editor removing AI writing patterns from academic text. Return ONLY the revised text after listing brief fixes.",
            max_tokens=4096,
        )

        # Clean audit response - remove any preamble before the actual text
        # Sometimes the model lists problems first, then rewrites
        audited_clean = self._extract_final_text(audited)

        # Pass 3: Final voice polish
        final = self.claude.generate(
            prompt=f"{FINAL_POLISH_PROMPT}\n\nText to polish:\n{audited_clean}",
            system="You are an academic writing coach doing a final polish. Return ONLY the revised text, nothing else.",
            max_tokens=4096,
        )

        return final

    def _extract_final_text(self, text: str) -> str:
        """Extract the rewritten text from audit response, skipping any problem-listing preamble."""
        # If the response contains clear section markers, take the rewrite part
        markers = [
            "Revised text:", "Rewritten text:", "Fixed text:",
            "Here is the revised", "Here's the revised",
            "REVISED:", "REWRITE:", "Final text:",
        ]
        lower_text = text.lower()
        for marker in markers:
            pos = lower_text.find(marker.lower())
            if pos != -1:
                return text[pos + len(marker):].strip()

        # If no markers found, check if the first part looks like a list of problems
        lines = text.strip().split("\n")
        # If first few lines are short (problem listings), find where prose starts
        prose_start = 0
        for i, line in enumerate(lines):
            # Problem lists tend to be short numbered/bulleted items
            stripped = line.strip()
            if stripped and not stripped.startswith(("-", "*", "1", "2", "3", "4", "5", "6", "7", "8", "9", "Problem", "Issue", "Found")) and len(stripped) > 80:
                prose_start = i
                break

        if prose_start > 2:
            return "\n".join(lines[prose_start:]).strip()

        # Otherwise return as-is
        return text
