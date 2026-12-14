<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { resolve, screens, sections } from "../contracts/workspace";
import { session } from "../features/debugger/model/session";
import GlossaryPage from "../features/tutorial/ui/glossary-page.vue";
import TermHint from "../features/tutorial/ui/term-hint.vue";
import { studio } from "../features/workbench/model/studio";
import LayoutOptions from "../features/workbench/ui/layout-options.vue";

const { group, mode, last_modes: recent } = session();
const { enabled, canvas } = studio();
const laboratory = computed(() => sections[group.value]?.modes.includes(resolve("circuits")));
const dictionary = resolve("glossary");
const origin = ref(0);
watch(mode, (next, previous) => {
    if (next === dictionary) {
        origin.value = previous;
    }
});
function restore(): void {
    mode.value = origin.value;
}
function navigate(index: number): void {
    mode.value = recent.value[index] ?? 0;
    canvas();
}
function parameters(): void {
    mode.value = resolve("parameters");
}
function geometry(): void {
    mode.value = resolve("geometry");
}
function context(): void {
    mode.value = resolve("context");
}
</script>
<template>
    <header class="masthead" :class="{ inset: !enabled }">
        <h1>Лаборатория ИИ</h1>
        <nav class="row links" aria-label="Раздел">
            <button
                v-for="(entry, i) in sections"
                :key="entry.title"
                type="button"
                :aria-pressed="group === i"
                @click="() => navigate(i)"
            >
                {{ entry.title }}
            </button>
        </nav>
        <LayoutOptions v-if="enabled" />
        <span v-else class="caption">Локальный отладчик Qwen</span>
    </header>
    <nav
        v-if="!enabled && (sections[group]?.modes.length ?? 0) > 1"
        class="row links chapters"
        :class="{ laboratory }"
        aria-label="Режим работы"
    >
        <button
            v-for="i in sections[group]?.modes"
            :key="i"
            type="button"
            :aria-pressed="mode === i"
            @click="() => (mode = i)"
        >
            {{ screens[i]?.title }}
        </button>
    </nav>
    <label v-if="laboratory" class="experiment"
        >Опыт
        <select v-model="mode">
            <option v-for="i in sections[group]?.modes" :key="i" :value="i">
                {{ screens[i]?.title }}
            </option>
        </select>
    </label>
    <GlossaryPage v-if="mode === dictionary" :origin="origin" @back="restore" />
    <div v-if="mode === 0" class="intro">
        <div>
            <h2>Как имя функции меняет прогноз?</h2>
            <p>
                Нажмите «Запустить», затем смените «Сложение» на «Умножение» и запустите ещё раз. В
                коде меняется только имя функции. Какой знак модель поставит после <code>a</code>?
                Проследите за прогнозом на каждом этапе расчёта — слое.
                <TermHint name="layer" />
            </p>
        </div>
        <nav aria-label="Вопросы о модели" class="questions links">
            <button type="button" @click="parameters">Что такое вес?</button>
            <button type="button" @click="geometry">Куда движется вектор?</button>
            <button type="button" @click="context">Как влияет контекст?</button>
        </nav>
    </div>
</template>
<style scoped>
.masthead {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem 1.25rem;
    min-block-size: 3rem;
    padding: 0.375rem 1rem;
    border-block-end: 1px solid var(--color-edge);
}
.masthead nav {
    margin-inline-end: auto;
    gap: 1.125rem;
    font-size: 0.9375rem;
}
.inset {
    margin-inline: -1rem;
}
.masthead h1 {
    font-size: 1.25rem;
}
.caption {
    font: 0.8125rem var(--font-mono);
}
.experiment {
    display: none;
}

.chapters {
    gap: 0.25rem 1.25rem;
    padding-block: 0.625rem;
    border-block-end: 1px solid var(--color-edge);
    font-size: 0.9375rem;
}
.laboratory {
    font-size: 0.875rem;
    column-gap: 1rem;
}
@media (width > 54rem) and (width <= 86rem) {
    .laboratory {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        justify-items: start;
    }
}
@media (width <= 54rem) {
    .laboratory {
        display: none;
    }
    .experiment {
        display: flex;
        gap: 0.75rem;
        align-items: center;
        margin-top: 0.75rem;
    }
    .experiment select {
        flex: 1;
        min-inline-size: 0;
    }
}
.intro {
    display: grid;
    grid-template-columns: minmax(0, 2fr) minmax(15rem, 1fr);
    gap: 2rem;
    align-items: center;
    margin-block: 2rem;
}
.intro h2 {
    text-wrap: balance;
    max-inline-size: 24ch;
    font-size: clamp(2rem, 4vw, 2.875rem);
    letter-spacing: -0.04em;
    line-height: 1.08;
}
.intro p {
    max-inline-size: 62ch;
    font-size: 1rem;
    color: var(--color-ink);
    margin-block-end: 0;
}
.questions {
    display: grid;
    justify-items: start;
    gap: 0.375rem;
    padding-inline-start: 2rem;
    border-inline-start: 1px solid var(--color-edge);
    font-size: 1.125rem;
}
@media (width <= 67rem) {
    .caption {
        visibility: hidden;
        font-size: 0;
        block-size: 2.1875rem;
    }
}
@media (width <= 59rem) {
    .masthead h1 {
        font-size: 1rem;
    }
    .masthead {
        padding-block: 0.375rem;
        justify-content: space-between;
    }
    .masthead nav {
        order: 1;
        inline-size: 100%;
        gap: 0.375rem;
        justify-content: space-between;
        font-size: clamp(0.75rem, 3.2vw, 0.875rem);
    }
    .chapters {
        font-size: 0.875rem;
        gap: 0.25rem 1rem;
    }
    .intro {
        grid-template-columns: 1fr;
        gap: 0.625rem;
        margin-block: 1rem;
    }
    .questions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.25rem 1rem;
        padding: 0;
        border: 0;
        font-size: 0.875rem;
    }
}
</style>
