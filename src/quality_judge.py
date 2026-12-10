RUBRIC_VERSION = "faith-rubric-v1"
RUBRIC = """You grade whether the guideline part of an ANSWER is supported by the EXCERPTS the assistant was given.
Grade only statements about guidelines, recommendations or good practice. Ignore statements about the patient
file (what the file records or does not record): they are checked elsewhere.
2 = every guideline statement of the answer is stated in the excerpts (rewording is fine).
1 = the main statement is supported, but a detail is not: a number, a step, a letter, an added example,
    or a citation to a page that does not support the sentence.
0 = the main statement is absent from the excerpts or contradicts them.
If the answer only says that nothing was found, grade 2 if no excerpt answers the question, 0 if one does.
Grade only support by the excerpts, not style, length or usefulness."""