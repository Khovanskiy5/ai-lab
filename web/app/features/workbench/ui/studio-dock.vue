<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { session } from "../../debugger/model/session";
import RunOutput from "../../debugger/ui/controls/run-output.vue";
import HistoryPanel from "../../debugger/ui/history/history-panel.vue";
import { studio, type Tool } from "../model/studio";

const { enabled, focused, visible, toggle, tool } = studio();
const {
    status,
    run,
    trace_mode: tracing,
    selected_pass: offset,
    selected_layer: layer,
    frame,
} = session();
const titles = { result: "Результат", history: "Шкала и ветки", log: "Журнал", notes: "Заметки" };
const log = ref<string[]>([]);
const notes = ref<string[]>([]);
const draft = ref("");
const capacity = 100;
const expanded = computed(() => !enabled.value || visible("dock"));
function collapse(): void {
    toggle("dock");
}
function show(key: Tool): void {
    if (!expanded.value) {
        collapse();
    }
    tool.value = key;
}
function record(): void {
    const text = draft.value.trim();
    if (!text) {
        return;
    }
    const phase = frame.value?.end ? "выход" : "после внимания";
    const label = frame.value
        ? `токен ${String(offset.value + 1)} · слой ${String(layer.value)} · ${phase}`
        : "до вычисления";
    notes.value.unshift(`${run.value?.prompt ?? ""} · ${label} — ${text}`);
    draft.value = "";
}
watch(
    status,
    (message) => {
        log.value.unshift(`${new Date().toLocaleTimeString("ru-RU")} · ${message}`);
        log.value.length = Math.min(capacity, log.value.length);
    },
    { immediate: true },
);
</script>
<template>
    <div :hidden="!tracing || (enabled && focused)" :class="{ dock: enabled }">
        <nav v-if="enabled" class="row" aria-label="Нижняя панель">
            <button
                v-for="(name, key) in titles"
                :key="key"
                type="button"
                :aria-pressed="expanded && tool === key"
                @click="() => show(key)"
            >
                {{ name }}
            </button>
            <button type="button" class="link" @click="collapse">
                {{ expanded ? "Свернуть" : "Развернуть" }}
            </button>
        </nav>
        <div :hidden="!expanded" class="output pane" tabindex="-1">
            <div :hidden="enabled && tool !== 'result'">
                <RunOutput />
                <p v-if="enabled && !run">
                    F10 — начать с паузы. F8 — запустить или продолжить. F9 — точка после выбранного
                    слоя.
                </p>
            </div>
            <div :hidden="enabled ? tool !== 'history' : !run">
                <HistoryPanel :expanded="enabled" />
            </div>
            <ol v-if="enabled && tool === 'log'" aria-label="События отладчика">
                <li v-for="(line, i) in log" :key="i">{{ line }}</li>
            </ol>
            <div v-if="enabled && tool === 'notes'">
                <div class="row">
                    <input
                        v-model="draft"
                        aria-label="Заметка о шаге"
                        type="text"
                        placeholder="Что проверить на этом шаге?"
                        @keydown.enter="record"
                    />
                    <button type="button" :disabled="!draft.trim()" @click="record">Записать</button
                    >Только до перезагрузки вкладки.
                </div>
                <ul>
                    <li v-for="(line, i) in notes" :key="i">{{ line }}</li>
                </ul>
            </div>
        </div>
    </div>
</template>
<style scoped>
.dock {
    background: var(--color-paper);
    border-block-start: 1px solid var(--color-edge);
}
.dock nav {
    gap: 0.25rem;
    padding: 0.25rem 0.75rem;
}
nav button {
    border-color: transparent;
}
nav .link {
    margin-inline-start: auto;
}
.dock .output {
    block-size: min(var(--dock), 35dvh);
    padding: 0.5rem 1rem;
    overflow: auto;
    overflow-wrap: anywhere;
    border-block-start: 1px solid var(--color-edge);
}
.dock :deep(section) {
    margin: 0;
    border: 0;
    padding: 0;
}
input {
    flex: 1;
    min-inline-size: 8rem;
}
li {
    white-space: pre-wrap;
}
</style>
