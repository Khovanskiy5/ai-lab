<script setup lang="ts">
import { computed, ref, useTemplateRef } from "vue";

import { resolve, screens } from "../../../contracts/workspace";
import { session } from "../../debugger/model/session";
import { shortcuts } from "../model/shortcuts";
import { studio } from "../model/studio";

const {
    mode,
    selected_pass: offset,
    layer_count: layers,
    current,
    inspect,
    jump,
    toggle,
    selected_layer: layer,
} = session();
const { focused, enabled, reveal } = studio();
const dialog = useTemplateRef<HTMLDialogElement>("palette");
const query = ref("");
const shortcutLabel = /Mac|iPhone|iPad/u.test(navigator.userAgent) ? "⌘ K" : "Ctrl K";
interface Action {
    name: string;
    execute: () => void;
}
function visit(index: number): void {
    if (!enabled.value) {
        mode.value = resolve("network");
    }
    inspect(offset.value, index);
    reveal();
}
function layerAction(index: number): Action {
    const frame = current.value?.layers[index - 1];
    const leader = (frame?.end ?? frame?.middle)?.top[0]?.[0] ?? "нет записи";
    return {
        name: `Слой ${String(index)} · ${leader}`,
        execute: () => {
            visit(index);
        },
    };
}
function focus(): void {
    focused.value = !focused.value;
}
function point(): void {
    toggle(layer.value);
}
const actions = [
    { name: "Вернуться к текущему шагу", execute: jump },
    { name: "Точка останова на выбранном слое · F9", execute: point },
    { name: "Режим концентрации", execute: focus },
];
const entries = computed(() => [
    ...(enabled.value ? actions : []),
    ...screens.map((screen, index) => ({
        name: screen.title,
        execute: () => {
            mode.value = index;
        },
    })),
    ...Array.from({ length: layers.value }, (_, i) => layerAction(i + 1)),
]);
const matches = computed(() =>
    entries.value.filter((action) =>
        action.name.toLowerCase().includes(query.value.toLowerCase().trim()),
    ),
);
function open(): void {
    query.value = "";
    dialog.value?.showModal();
    dialog.value?.querySelector("input")?.focus();
}
function close(): void {
    dialog.value?.close();
}
function choose(action: Action): void {
    close();
    action.execute();
}
function first(): void {
    const item = matches.value[0];
    if (item) {
        choose(item);
    }
}
shortcuts(open);
</script>
<template>
    <button type="button" class="search" aria-label="Команды и переходы" @click="open">
        <span>Найти раздел, слой или команду</span> <kbd>{{ shortcutLabel }}</kbd>
    </button>
    <dialog ref="palette" aria-label="Команды и переходы">
        <div class="row between">
            <h2>Команды и переходы</h2>
            <button type="button" @click="close">Закрыть</button>
        </div>
        <label
            ><span aria-hidden="true">➜ <b>~</b> <strong>$</strong></span
            ><input
                v-model="query"
                aria-label="Раздел, слой или лидер"
                type="search"
                placeholder="Например: слой 12"
                @keydown.enter.prevent="first"
        /></label>
        <div class="matches">
            <button
                v-for="entry in matches"
                :key="entry.name"
                type="button"
                @click="() => choose(entry)"
            >
                {{ entry.name }}
            </button>
            <p v-if="!matches.length">Совпадений нет.</p>
        </div>
    </dialog>
</template>
<style scoped>
.search,
.matches button,
input,
dialog button {
    font: inherit;
    border: 0;
    background: transparent;
    color: inherit;
}
.search {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex: 1;
    gap: 0.5rem;
    min-inline-size: 0;
    padding: 0.25rem 0;
    color: var(--color-terminal-dim);
}
.search span {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
kbd {
    border: 1px solid currentColor;
    border-radius: 0.3125rem;
    font: inherit;
    white-space: nowrap;
    padding-inline: 1rem;
    color: var(--color-terminal-ink);
}
.search:focus-visible,
dialog :focus-visible {
    outline-color: var(--color-terminal-ink);
}
.search:hover,
dialog button:hover {
    color: var(--color-terminal-ink);
}
dialog {
    color-scheme: dark;
    inline-size: min(40rem, 94vw);
    padding: 0.75rem;
    background: var(--color-terminal);
    color: var(--color-terminal-ink);
    font: inherit;
    border: 1px solid var(--color-terminal-field);
    border-radius: 0.5rem;
    box-shadow: 0 1.5rem 3rem -1rem rgb(0 0 0 / 55%);
}
dialog::backdrop {
    background: rgb(0 0 0 / 55%);
}
h2 {
    color: inherit;
    font: inherit;
}
label {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    border-block-end: 1px solid var(--color-terminal-field);
    margin-block-end: 0.375rem;
}
label span {
    color: var(--color-online);
    white-space: nowrap;
}
b {
    color: var(--color-path);
}
strong {
    color: var(--color-prompt);
}
input {
    min-inline-size: 0;
    flex: 1;
    font-size: 1rem;
    border-radius: 0;
}
input:focus-visible {
    outline-color: transparent;
    box-shadow: inset 0 -2px var(--color-prompt);
}
input::placeholder,
.matches p {
    color: var(--color-terminal-dim);
}
.matches {
    display: grid;
    overflow: auto;
    max-block-size: 48dvh;
    padding: 0.25rem;
}
.matches button {
    text-align: start;
    font-weight: 400;
}
.matches button:is(:hover, :focus-visible),
.matches:not(:focus-within, :hover) button:first-child {
    background: var(--color-terminal-field);
}
@media (width <= 40rem) {
    kbd {
        padding-inline: 0.375rem;
    }
    .search {
        font-size: 0.8125rem;
    }
}
</style>
