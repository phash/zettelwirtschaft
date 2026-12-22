import { describe, expect, it } from 'vitest'
import { answerText, isYesNo, targetField } from './reviewAnswers'

describe('reviewAnswers', () => {
  it('stellt Antworten wie das Backend dar', () => {
    expect(answerText({ confirmed: true })).toBe('Ja')
    expect(answerText({ confirmed: false })).toBe('Nein')
    expect(answerText({ confirmed: false, answer: 'ACME' })).toBe('Nein: ACME')
    expect(answerText({ answer: '12,50' })).toBe('12,50')
  })

  it('erkennt Ja/Nein-Fragen und das Zielfeld', () => {
    expect(isYesNo({ answer_mode: 'confirm' })).toBe(true)
    expect(isYesNo({ answer_mode: 'text' })).toBe(false)
    expect(isYesNo({})).toBe(false)
    expect(targetField({ target_field: 'issuer', field_affected: null })).toBe('issuer')
    expect(targetField({ field_affected: null })).toBeNull()
  })
})
