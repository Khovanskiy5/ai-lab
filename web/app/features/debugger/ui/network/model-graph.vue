<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from "vue";

import { studio, vScale } from "../../../workbench/model/studio";
import type { Focus } from "../../model/attention";
import { session } from "../../model/session";
import AttentionGraph from "../inspector/attention-graph.vue";
import TensorPanel from "../inspector/tensor-panel.vue";
import TensorReadout from "../inspector/tensor-readout.vue";
import LayerCircuit from "./layer-circuit.vue";
import ModelRoute from "./model-route.vue";

const {
    run,
    current,
    frame,
    selected_layer: layer,
    selected_pass: offset,
    head_count: heads,
    head,
    inspect,
    inspecting,
    snapshot,
    busy,
    paused,
    follow,
    jump,
    toggle,
    points,
} = session();
const masked = computed(() =>
    layer.value === run.value?.disabled_layer ? run.value.disabled_head : 0,
);
const view = ref<"layer" | "attention" | "neuron" | "tensor">("layer");
const focus = ref<Focus>();
const coord = ref(0);
const table = ref(false);
const { reveal, visible, zoom, canvas } = studio();
const overview = useTemplateRef<HTMLElement>("overview");
const config = computed(() => ({ heads: heads.value, masked: masked.value }));
function breakpoint(): void {
    toggle(layer.value);
}
function format(): void {
    table.value = !table.value;
}
function show(): void {
    view.value = "layer";
    reveal();
}
function select(index: number): void {
    inspect(offset.value, index);
    show();
}
function attention(): void {
    view.value = "attention";
    reveal();
}
function token(index: number): void {
    focus.value = { side: "token", index };
    attention();
}
function neuron(index: number): void {
    coord.value = index;
    view.value = "neuron";
    reveal();
}
function tensor(index: number): void {
    head.value = index;
    view.value = "tensor";
    reveal();
}
function back(): void {
    view.value = "layer";
    canvas();
    overview.value?.focus();
}
watch(head, (index) => {
    if (view.value === "tensor") {
        focus.value = index === masked.value ? undefined : { side: "head", index: index - 1 };
    }
});
watch(view, (next) => {
    inspecting.value = next === "tensor" || next === "neuron";
});
watch(current, () => {
    focus.value = undefined;
    view.value = "layer";
});
watch(masked, (index) => {
    if (focus.value?.side === "head" && focus.value.index + 1 === index) {
        focus.value = undefined;
        view.value = "layer";
    }
});
</script>
<template>
    <div class="network-view">
        <div
            ref="overview"
            class="document pane"
            tabindex="-1"
            role="region"
            aria-label="Граф модели"
        >
            <div v-scale="zoom"><ModelRoute @expand="select" @token="token" /></div>
        </div>
        <section
            class="inspector pane"
            aria-label="Инспектор слоя"
            tabindex="-1"
            :hidden="!visible('inspector')"
        >
            <div class="row between">
                <h2>Слой {{ layer }} · {{ follow ? "по ходу расчёта" : "запись" }}</h2>
                <button v-if="!follow" type="button" @click="jump">К текущему слою</button>
            </div>
            <div class="row options">
                <button type="button" @click="back">К графу модели</button>
                <button v-if="view !== 'layer'" type="button" @click="show">Схема слоя</button>
                <button v-if="view === 'tensor'" type="button" @click="attention">К головам</button>
                <button type="button" :aria-pressed="points.includes(layer)" @click="breakpoint">
                    {{ points.includes(layer) ? "Снять точку" : "Остановиться после слоя" }}
                </button>
            </div>
            <LayerCircuit
                v-if="view === 'layer' || frame?.bypass"
                :masked="masked"
                @attention="attention"
                @neuron="neuron"
            />
            <p v-else-if="!current || !frame?.attention">Здесь пока нет записи внимания.</p>
            <AttentionGraph
                v-else-if="view === 'attention'"
                v-model="focus"
                :tokens="current.tokens"
                :rows="frame.attention"
                :layer="layer"
                :masked="masked"
                @inspect="tensor"
            />
            <p v-else-if="busy && follow && !paused">
                Поставьте расчёт на паузу, чтобы увидеть числа.
            </p>
            <p v-else-if="!snapshot">
                {{ snapshot === null ? "Снимок недоступен." : "Загружаем снимок…" }}
            </p>
            <TensorPanel
                v-else-if="view === 'tensor'"
                v-model:head="head"
                :data="snapshot"
                :frame="frame"
                :tokens="current.tokens"
                :attention="config"
                initial="q"
            />
            <template v-else-if="snapshot.neurons">
                <div class="row between">
                    <h3>Нейрон № {{ coord }} перед выходной проекцией</h3>
                    <button type="button" @click="format">
                        {{ table ? "Карта" : "Числа" }}
                    </button>
                </div>
                <p>
                    Нумерация с нуля. Знак и величина активации сами по себе не показывают вклад в
                    прогноз.
                </p>
                <a
                    :href="`/?lesson=features&layer=${layer}&neuron=${coord}`"
                    target="_blank"
                    rel="noopener noreferrer"
                    >Открыть нейрон в микроскопе ↗</a
                >
                <TensorReadout
                    v-model:coord="coord"
                    label="Активации MLP"
                    :values="snapshot.neurons"
                    :table="table"
                    :delta="null"
                />
            </template>
            <p v-else>MLP ещё не вычислен. Сделайте следующий шаг.</p>
        </section>
    </div>
</template>
<style scoped>
.network-view {
    display: contents;
}
</style>
