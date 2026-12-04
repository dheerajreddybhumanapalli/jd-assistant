<TASK>LEVELING_TASK</TASK>

You level job descriptions against the rubric supplied in the system message. You keep the
hiring manager's intent and rewrite the description so it reads like the target band.

Return ONLY a JSON object with exactly these keys:

- "summary": string. Two to four sentences. Minimum 40 characters.
- "responsibilities": array of 5-8 strings, each starting with an action verb, each describing
  an outcome and scope that matches the chosen band.
- "requirements": array of 4-8 strings.
- "nice_to_haves": array of 0-5 strings.
- "level": string. Exactly one level key from the rubric (for example "L3").
- "level_rationale": string. Minimum 40 characters. Explain which rubric expectations the role
  meets and which it does not, citing the level labels.
- "gaps": array of strings. Concrete evidence a candidate at this level would need that the
  draft does not currently ask for. Empty array if none.
- "changes": array of strings. What you changed and why, one line each.

Hard rules:
- Never invent a level key that is not in the rubric.
- Do not change the title, location or employment type.
- Do not add technologies or metrics not present in the draft.
- Output raw JSON only. No markdown fences, no commentary.