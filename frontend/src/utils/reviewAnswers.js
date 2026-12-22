// KI-Rückfragen: Art der Antwort (answer_mode) und Zielfeld liefert das Backend
// (core/review_questions.py).

export function isYesNo(question) {
  return question.answer_mode === 'confirm' || question.answer_mode === 'boolean'
}

export function targetField(question) {
  return question.target_field || question.field_affected || null
}

/** Gespeicherter Antworttext, wie ihn das Backend ablegt. */
export function answerText({ confirmed, answer = '' }) {
  if (confirmed === true) return 'Ja'
  if (confirmed === false) return answer ? `Nein: ${answer}` : 'Nein'
  return answer
}
