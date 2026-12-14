<script setup lang="ts">
import { computed, ref } from "vue";

import TermHint from "../../../tutorial/ui/term-hint.vue";
import { session } from "../../model/session";
import TraceHelp from "../trace-help.vue";
import ActivationEditor from "./activation-editor.vue";
import AttentionGraph from "./attention-graph.vue";
import LayerView from "./layer-view.vue";
import TensorPanel from "./tensor-panel.vue";

const {
    current,
    selected_pass: offset,
    follow,
    frame,
    inspecting,
    snapshot,
    head_count: heads,
    head,
    initial,
    selected_layer: layer,
    run,
    busy,
    paused,
    layer_count: layers,
} = session();
const masked = computed(() =>
    layer.value === run.value?.disabled_layer ? run.value.disabled_head : 0,
);
const attention = computed(() => ({ heads: heads.value, masked: masked.value }));
const graph = ref(new URLSearchParams(location.search).get("view") === "graph");
function connections(): void {
    graph.value = true;
    inspecting.value = false;
}
function inspect(index: number): void {
    head.value = index;
    initial.value = "q";
    details();
}
function summary(): void {
    graph.value = false;
    inspecting.value = false;
}
function details(): void {
    inspecting.value = true;
}
</script>
<template>
    <section>
        <div v-if="current" class="row between">
            <b>Токен {{ offset + 1 }} · {{ current.target ?? "в работе" }}</b
            ><span>{{ follow ? "Следим за расчётом" : "Просмотр записи" }}</span>
        </div>
        <details v-if="current">
            <summary>Входные токены ({{ current.tokens.length }})</summary>
            <div class="row">
                <code v-for="(token, i) in current.tokens" :key="i">{{ token }}</code>
            </div>
        </details>
        <div class="row options">
            <button type="button" :aria-pressed="!inspecting && !graph" @click="summary">
                Сводка
            </button>
            <button type="button" :aria-pressed="graph && !inspecting" @click="connections">
                Граф связей
            </button>
            <button type="button" :aria-pressed="inspecting" @click="details">
                Числа и формулы
            </button>
            <TermHint name="tensor" />
        </div>
        <div v-if="frame?.edit" class="compare">
            Активация MLP №{{ frame.edit.neuron }}: {{ frame.edit.before }} →
            {{ frame.edit.after }}.
        </div>
        <div v-if="frame?.patched" class="compare">
            Выход последней позиции заменён закреплённым вектором.
        </div>
        <ActivationEditor />
        <template v-if="inspecting && frame && current">
            <TensorPanel
                v-if="snapshot"
                v-model:head="head"
                :data="snapshot"
                :frame="frame"
                :tokens="current.tokens"
                :attention="attention"
                :initial="initial"
            />
            <p v-else>
                {{
                    busy && !paused && follow
                        ? "Поставьте на паузу или выберите записанный слой, чтобы раскрыть числа."
                        : "Загружаем снимок…"
                }}
            </p>
        </template>
        <template v-else-if="graph && current && frame">
            <AttentionGraph
                v-if="frame.attention"
                :tokens="current.tokens"
                :rows="frame.attention"
                :masked="masked"
                :layer="layer"
                @inspect="inspect"
            />
            <p v-else>Слой {{ layer }} пропущен. Для него нет расчёта внимания.</p>
        </template>
        <LayerView
            v-else-if="frame && current"
            :frame="frame"
            :pass="current"
            :index="layer"
            :count="layers"
            :masked="masked"
        />
        <template v-else-if="run"
            ><h2>Слой {{ layer }}</h2>
            <p>
                Для этой позиции ещё нет записи. Выберите пройденный слой или вернитесь к текущему
                шагу.
            </p></template
        >
        <p v-else-if="graph && !inspecting">
            Нажмите F10 для остановки после первого расчёта внимания. Здесь появятся связи токенов и
            голов.
        </p>
        <TraceHelp />
    </section>
</template>
