<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useId, useTemplateRef } from "vue";

import { resolve, screens } from "../../../contracts/workspace";
import { viewer } from "../../debugger/model/viewer";
import { glossary, type Topic } from "../model/glossary";
import { lessons } from "../model/lessons";
import { topic } from "../model/topics";
import ActivationTrial from "./activation-trial.vue";
import FilterTrial from "./filter-trial.vue";

const { mode, isDemo } = viewer();
const id = useId();
const panel = useTemplateRef<HTMLDialogElement>("panel");
const heading = useTemplateRef<HTMLElement>("heading");
const current = ref<Topic>("token");
const trail = ref<Topic[]>([]);
const lesson = computed(() => lessons[current.value]);
const target = computed(() => resolve(lesson.value[4]));
function address(name?: Topic): void {
    const url = new URL(location.href);
    if (name && mode.value === resolve("glossary")) {
        url.searchParams.set("term", name);
    } else {
        url.searchParams.delete("term");
    }
    history.replaceState(history.state, "", url);
}
function clear(): void {
    address();
}
function reveal(name: Topic): void {
    address(name);
    current.value = name;
    panel.value?.querySelector("details")?.removeAttribute("open");
    void nextTick(() => {
        panel.value?.showModal();
        heading.value?.focus({ preventScroll: true });
        panel.value?.scrollTo(0, 0);
    });
}
function read(name: Topic): void {
    trail.value = [];
    reveal(name);
}
function related(name: Topic): void {
    trail.value.push(current.value);
    reveal(name);
}
function back(): void {
    const name = trail.value.pop();
    if (name) {
        reveal(name);
    }
}
function close(): void {
    panel.value?.close();
}
function visit(): void {
    close();
    document.querySelector<HTMLDialogElement>("dialog[open]")?.close();
    mode.value = target.value;
}
onMounted(() => {
    const name = new URLSearchParams(location.search).get("term");
    if (mode.value === resolve("glossary") && name !== null && topic(name)) {
        read(name);
    }
});
defineExpose({ read });
</script>
<template>
    <dialog ref="panel" class="reader" :aria-labelledby="id" @close="clear">
        <div class="row controls">
            <button v-if="trail.length" type="button" @click="back">← Назад</button>
            <button type="button" @click="close">Закрыть</button>
        </div>
        <article>
            <h2 :id="id" ref="heading" tabindex="-1">{{ glossary[current][0] }}</h2>
            <p>{{ glossary[current][1] }}</p>
            <h3>Как это работает</h3>
            <p>{{ lesson[0] }}</p>
            <p class="example"><b>Пример.</b> {{ lesson[1] }}</p>
            <FilterTrial v-if="current === 'filters'" />
            <ActivationTrial v-if="current === 'activation'" />
            <h3>Проверьте себя</h3>
            <p>{{ lesson[2] }}</p>
            <details>
                <summary>Посмотреть ответ</summary>
                <p>{{ lesson[3] }}</p>
            </details>
            <h3>Связанные понятия</h3>
            <div class="row">
                <button
                    v-for="name in lesson[5]"
                    :key="name"
                    type="button"
                    class="link"
                    @click="() => related(name)"
                >
                    {{ glossary[name][0] }}
                </button>
            </div>
            <button v-if="!isDemo" type="button" class="primary" @click="visit">
                Перейти: {{ screens[target]?.title }} →
            </button>
        </article>
    </dialog>
</template>
<style scoped>
.reader {
    inline-size: min(60rem, 96vw);
    max-inline-size: 96vw;
    max-block-size: 92dvh;
    padding: 0 clamp(1rem, 3vw, 2rem) 2rem;
    color: var(--color-ink);
    background: var(--color-paper);
    border: 1px solid var(--color-edge);
    border-radius: 0.875rem;
    overscroll-behavior: contain;
}
.reader::backdrop {
    background: rgb(0 0 0 / 45%);
}
.controls {
    position: sticky;
    inset-block-start: 0;
    justify-content: end;
    padding-block: 0.75rem;
    background: var(--color-paper);
    z-index: 1;
}
.reader :deep(p) {
    font-size: 1rem;
    color: var(--color-ink);
    line-height: 1.6;
}
.reader :deep(h3),
.primary {
    margin-block-start: 1.5rem;
}
.example {
    padding: 1rem;
    background: var(--color-wash);
    border-inline-start: 3px solid var(--color-action);
}
</style>
