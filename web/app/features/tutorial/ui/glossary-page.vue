<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from "vue";

import { screens } from "../../../contracts/workspace";
import { glossary } from "../model/glossary";
import { guides, search } from "../model/topics";

const { origin } = defineProps<{
    /** Экран, с которого открыли словарь. */
    origin: number;
}>();
const emit = defineEmits<{ back: [] }>();
const query = ref("");
const field = useTemplateRef<HTMLInputElement>("field");
const source = computed(() => screens[origin] ?? screens[0]);
const preferred = computed(() => guides[source.value.slug]);
const matches = computed(() => search(query.value, preferred.value));
function reset(): void {
    query.value = "";
    field.value?.focus();
}
function back(): void {
    emit("back");
}
onMounted(() => field.value?.focus());
</script>
<template>
    <section class="glossary">
        <div class="row between">
            <h2>Словарь</h2>
            <button type="button" class="link" @click="back">
                ← Вернуться: {{ source.title }}
            </button>
        </div>
        <p>
            Сначала — понятия из раздела «{{ source.title }}». Нажмите на название, чтобы открыть
            пример и проверить себя.
        </p>
        <div class="row">
            <input
                ref="field"
                v-model="query"
                type="search"
                aria-label="Поиск в словаре"
                placeholder="Например: слой, QKV или вероятность"
            />
            <button v-if="query" type="button" @click="reset">Очистить</button>
            <small role="status">{{
                matches.length
                    ? `Найдено: ${matches.length}`
                    : "Ничего не найдено. Попробуйте часть слова."
            }}</small>
        </div>
        <div class="definitions">
            <article v-for="key in matches" :key="key">
                <h3>
                    <button
                        class="link read-term"
                        type="button"
                        :value="key"
                        aria-haspopup="dialog"
                    >
                        {{ glossary[key][0] }} →
                    </button>
                </h3>
                <p>{{ glossary[key][1] }}</p>
            </article>
        </div>
    </section>
</template>
<style scoped>
.glossary {
    border: 0;
    padding-inline: 0;
}
.glossary input {
    inline-size: min(100%, 32rem);
    font-size: 1rem;
}
.definitions {
    margin-block-start: 1.5rem;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 23rem), 1fr));
    gap: 1rem 2rem;
}
article {
    padding-block-start: 1rem;
    border-block-start: 1px solid var(--color-edge);
}
article button {
    font: inherit;
    text-align: start;
}
article p {
    color: var(--color-ink);
    font-size: 1rem;
    line-height: 1.6;
}
</style>
