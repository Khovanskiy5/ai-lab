<script setup lang="ts">
import { useTemplateRef } from "vue";

import { screens, sections } from "../../../contracts/workspace";
import { session } from "../../debugger/model/session";
import RunToolbar from "../../debugger/ui/controls/run-toolbar.vue";
import TraceSetup from "../../debugger/ui/controls/trace-setup.vue";
import { normal, studio } from "../model/studio";

const {
    mode,
    group,
    prompt,
    selected_pass: offset,
    selected_layer: layer,
    follow,
    jump,
    busy,
    auto,
} = session();
const { focused, visible, toggle, zoom, canvas } = studio();
const settings = useTemplateRef<HTMLDialogElement>("settings");
const minimum = 70;
const maximum = 170;
const increment = 10;
function select(index: number): void {
    mode.value = index;
    canvas();
}
function reset(): void {
    zoom.value = normal;
}
function enlarge(): void {
    zoom.value += increment;
}
function reduce(): void {
    zoom.value -= increment;
}
function tree(): void {
    toggle("tree");
}
function inspector(): void {
    toggle("inspector");
}
function focus(): void {
    focused.value = !focused.value;
}
function open(): void {
    settings.value?.showModal();
}
function close(): void {
    settings.value?.close();
}
</script>
<template>
    <div class="execution">
        <input
            v-model="prompt"
            type="text"
            maxlength="400"
            aria-label="Начало кода или текста"
            spellcheck="false"
            autocapitalize="off"
            :disabled="busy"
        />
        <button type="button" @click="open">Настройки{{ auto ? " · авто" : "" }}</button>
        <RunToolbar />
        <dialog ref="settings" aria-label="Настройки запуска">
            <div class="row between">
                <h2>Настройки запуска</h2>
                <button type="button" @click="close">Готово</button>
            </div>
            <TraceSetup />
        </dialog>
    </div>
    <div class="tabs">
        <button type="button" :aria-pressed="visible('tree')" @click="tree">Структура</button>
        <nav aria-label="Представления записи" class="row documents links">
            <button
                v-for="i in sections[group]?.modes"
                :key="i"
                type="button"
                :aria-pressed="mode === i"
                @click="() => select(i)"
            >
                {{ screens[i]?.title }}
            </button>
        </nav>
        <span class="breadcrumb"
            >{{ follow ? "Текущий" : "Запись" }} · токен {{ offset + 1 }} / слой {{ layer }}</span
        >
        <button v-if="!follow" type="button" @click="jump">К шагу</button>
        <div class="magnify" role="group" aria-label="Масштаб документа">
            <button
                type="button"
                aria-label="Уменьшить документ"
                :disabled="zoom <= minimum"
                @click="reduce"
            >
                −
            </button>
            <button type="button" title="Сбросить масштаб" @click="reset">{{ zoom }} %</button>
            <button
                type="button"
                aria-label="Увеличить документ"
                :disabled="zoom >= maximum"
                @click="enlarge"
            >
                +
            </button>
        </div>
        <button type="button" :aria-pressed="visible('inspector')" @click="inspector">
            Инспектор
        </button>
        <button type="button" :aria-pressed="focused" @click="focus">
            {{ focused ? "Вернуть панели" : "Фокус" }}
        </button>
    </div>
</template>
<style scoped>
.execution,
.tabs,
.magnify {
    display: flex;
    flex-wrap: wrap;
    gap: 0.375rem;
    align-items: center;
}
.execution,
.tabs {
    padding: 0.5rem 0.75rem;
    background: var(--color-paper);
    border-block-end: 1px solid var(--color-edge);
}
.documents {
    gap: 1rem;
}
nav button:not([aria-pressed="true"]) {
    border-color: transparent;
}
.breadcrumb {
    margin-inline-start: auto;
    color: var(--color-muted);
    font-size: 0.8125rem;
    padding-inline: 0.5rem;
}
.execution > input {
    flex: 1 1 13rem;
    min-inline-size: 0;
    max-inline-size: 30rem;
    font: 1rem/1.5 var(--font-mono);
}
.tabs {
    padding-block: 0.25rem;
}
.magnify button {
    min-inline-size: 2rem;
}
.magnify {
    flex-wrap: nowrap;
    gap: 0.125rem;
}
@media (width <= 40rem) {
    .execution,
    .tabs {
        gap: 0.25rem;
        padding: 0.25rem 0.5rem;
    }
    .documents {
        inline-size: 100%;
        justify-content: space-between;
        order: -1;
    }
    .breadcrumb,
    .magnify {
        order: 1;
    }
    .breadcrumb {
        margin-inline-start: 0;
    }
    .magnify {
        margin-inline-start: auto;
    }
    .execution :deep(.toolbar) {
        gap: 0.25rem;
    }
    .execution :deep(.status) {
        margin-inline-start: 0;
    }
}
</style>
