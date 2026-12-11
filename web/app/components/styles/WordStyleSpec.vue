<script setup lang="ts">
// The editor of a word style in All styles (E9.35, D2241, `ws-3-all-styles.png`): a row of choices for each thing a word
// style may say, each starting on "as the paragraph", and the palette's colours. Never a size, a spacing, a background
// or a colour of its own: a word style stands out from its paragraph only by what makes words stand out. Every change
// goes to every use (there is no "these words only", D306).
import { computed } from 'vue'
import { useI18n } from '~/lib/i18n'
import type { StyleView } from '~/lib/style-css'
import type { StyleHost } from '~/lib/style-host'
import { rowValue, wordRows } from '~/lib/word-styles'

const { t } = useI18n()
const props = defineProps<{ host: StyleHost; style: StyleView }>()

const rows = computed(() => wordRows(t))
const off = computed(() => props.host.readOnly)
const colour = computed(() => props.style.css.color ?? null)

async function choose(property: string, value: string | null) {
  if (off.value || rowValue(props.style.css, property) === value) return
  await props.host.change(props.style.id, value === null ? { unset: [property] } : { set: { [property]: value } })
}

/** Where its words would look like the paragraph around them (D2242): said, not forbidden. */
const lookAlikes = computed(() => (props.host.lookAlikes ? props.host.lookAlikes(props.style.id) : []))
</script>

<template>
  <div class="word-spec" data-testid="word-style-spec">
    <div v-for="row in rows" :key="row.property" class="row" role="radiogroup" :aria-label="row.label" :data-property="row.property">
      <span class="label">{{ row.label }}</span>
      <span class="choices">
        <button
          v-for="c in row.choices"
          :key="c.value ?? ''"
          type="button"
          role="radio"
          :aria-checked="rowValue(style.css, row.property) === c.value"
          :disabled="off"
          :data-value="c.value ?? 'same'"
          @click="choose(row.property, c.value)"
        >
          {{ c.label }}
        </button>
      </span>
    </div>
    <div class="row" role="radiogroup" :aria-label="t('Colour')" data-property="color">
      <span class="label">{{ t('Colour') }}</span>
      <span class="choices">
        <button type="button" role="radio" :aria-checked="colour === null" :disabled="off" data-value="same" @click="choose('color', null)">{{ t('Same') }}</button>
        <button
          v-for="role in host.roles"
          :key="role.id"
          type="button"
          role="radio"
          :aria-checked="colour === `@${role.id}`"
          :disabled="off"
          :data-value="`@${role.id}`"
          :title="role.purpose"
          @click="choose('color', `@${role.id}`)"
        >
          <i class="swatch" :style="{ background: role.colour }" />{{ role.name }}
        </button>
      </span>
    </div>
    <p class="note">{{ t('Palette colours only: no size, no colour of its own, no background.') }}</p>
    <p v-for="pair in lookAlikes" :key="pair.paragraph.id" class="alike" data-testid="look-alike">
      {{ t('In “{paragraph}”, words in “{word}” look like the words around them.', { paragraph: pair.paragraph.name, word: pair.word.name }) }}
    </p>
  </div>
</template>

<style scoped>
.word-spec {
  display: grid;
  gap: 8px;
}
.row {
  display: grid;
  grid-template-columns: 80px 1fr;
  align-items: center;
  gap: 8px;
}
.label {
  color: var(--muted);
  font-size: 12.5px;
}
.choices {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.choices button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 10px;
  border: 1px solid var(--line-field);
  border-radius: 6px;
  background: var(--surface);
  font-size: 12.5px;
}
.choices button[aria-checked='true'] {
  background: color-mix(in srgb, var(--app) 16%, transparent);
  border-color: var(--app);
  font-weight: 600;
}
.swatch {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.note {
  margin: 0;
  color: var(--muted);
  font-size: 11.5px;
}
.alike {
  margin: 0;
  padding: 7px 9px;
  border-radius: 8px;
  background: color-mix(in srgb, var(--apricot) 14%, white);
  font-size: 11.5px;
  color: var(--ink);
}
</style>
