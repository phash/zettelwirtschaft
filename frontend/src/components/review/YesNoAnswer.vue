<script setup>
// Antwort auf eine Ja/Nein-Frage der KI (#23): "Ja" genügt, "Nein" verlangt die
// richtige Angabe. Ausnahme answer_mode "boolean": dort ist "Nein" selbst der Wert.
import { computed, ref, useId } from 'vue'

const props = defineProps({
  question: { type: Object, required: true },
  // Beschriftung des betroffenen Felds, z.B. "Aussteller"; leer = kein Feld
  fieldLabel: { type: String, default: '' },
  // id des Elements mit dem Fragetext (für Screenreader)
  labelledby: { type: String, default: undefined },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['submit'])

const inputId = useId()
const rejecting = ref(false)
const correction = ref('')

const inputLabel = computed(() => (
  props.fieldLabel ? `${props.fieldLabel}: Was ist richtig?` : 'Was ist stattdessen richtig?'
))
const choices = computed(() => (props.question.suggested_answers || '')
  .split('|')
  .map((s) => s.trim())
  .filter((s) => s && !s.startsWith('NEU:') && !['ja', 'nein'].includes(s.toLowerCase())))

function answerNo() {
  if (props.question.answer_mode === 'boolean') emit('submit', { confirmed: false })
  else rejecting.value = true
}

function submitCorrection() {
  const answer = correction.value.trim()
  if (answer && !props.busy) emit('submit', { confirmed: false, answer })
}
</script>

<template>
  <div class="space-y-2" data-testid="yes-no-answer">
    <div role="group" :aria-labelledby="labelledby" class="flex gap-2">
      <button type="button" class="btn-primary text-sm" :disabled="busy" @click="emit('submit', { confirmed: true })">Ja</button>
      <button
        type="button"
        class="btn-secondary text-sm"
        :aria-expanded="question.answer_mode === 'boolean' ? undefined : rejecting"
        :disabled="busy"
        @click="answerNo"
      >Nein</button>
    </div>
    <form v-if="rejecting" class="space-y-2" @submit.prevent="submitCorrection">
      <label :for="inputId" class="block text-xs font-medium text-gray-600">{{ inputLabel }}</label>
      <div v-if="choices.length" class="flex flex-wrap gap-2">
        <button
          v-for="choice in choices"
          :key="choice"
          type="button"
          class="badge cursor-pointer bg-gray-100 text-gray-700 hover:bg-gray-200"
          @click="correction = choice"
        >{{ choice }}</button>
      </div>
      <div class="flex gap-2">
        <input :id="inputId" v-model="correction" class="input flex-1" required />
        <button type="submit" class="btn-primary text-sm" :disabled="busy || !correction.trim()">Beantworten</button>
      </div>
    </form>
  </div>
</template>
