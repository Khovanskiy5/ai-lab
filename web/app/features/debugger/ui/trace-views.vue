<script setup lang="ts">
import { computed, watch } from "vue";

import { resolve } from "../../../contracts/workspace";
import WalkThrough from "../../tutorial/ui/walk-through.vue";
import { studio, vScale } from "../../workbench/model/studio";
import { session } from "../model/session";
import FlowMap from "./flow-map.vue";
import InspectorPanel from "./inspector/inspector-panel.vue";
import LayerTimeline from "./layer-timeline.vue";
import ModelGraph from "./network/model-graph.vue";
import RouteTable from "./network/route-table.vue";
import PassGrid from "./pass-grid.vue";

const {
    mode,
    current,
    selected_pass: offset,
    width,
    layer_count: layers,
    vocab,
    head_count: heads,
    ready,
    busy,
    run,
    selected_layer: layer,
    auto,
    prompt,
    limit,
    points,
    disabled_layer: disabled,
    disabled_head: masked,
    patch_layer: patch,
    reference,
    delay,
    start,
    pin,
    guess_layer: guessed,
    prediction,
    initial,
    head,
    inspecting,
    inspect,
} = session();
const { enabled, visible, zoom, reveal: details } = studio();
function track(selector: string): void {
    const node = document.querySelector<HTMLElement>(`${selector}[aria-pressed="true"]`);
    const pane = node?.closest<HTMLElement>(".pane");
    if (!node || !pane || pane.clientHeight === 0 || pane.matches(":focus-within")) {
        return;
    }
    const bounds = pane.getBoundingClientRect();
    const item = node.getBoundingClientRect();
    if (item.bottom > bounds.bottom || item.top < bounds.top) {
        pane.scrollTop += item.top - bounds.top - (pane.clientHeight - item.height) / 2;
    }
}
watch(
    [layer, offset, mode],
    () => {
        if (enabled.value) {
            track(".explorer .layer button:last-child");
            track(".document .strand button");
        }
    },
    { flush: "post" },
);
function example(): void {
    auto.value = false;
    limit.value = 1;
    points.value = [];
    disabled.value = 0;
    patch.value = 0;
    reference.value = undefined;
    delay.value = 0;
    start();
}
function experiment({ layer: index, guess }: { layer: number; guess: string }): void {
    if (!run.value || busy.value) {
        return;
    }
    auto.value = false;
    pin();
    guessed.value = index;
    prediction.value = guess;
    prompt.value = run.value.prompt;
    limit.value = run.value.limit;
    disabled.value = index;
    masked.value = 0;
    points.value = [];
    start();
}
function reveal(index: number, options: { detail: boolean; stage?: string }): void {
    inspect(offset.value, index);
    initial.value = options.stage ?? (index === 1 ? "before" : "q");
    head.value = 1;
    mode.value = 1;
    inspecting.value = options.detail;
    details();
}
function tutorial(index: number): void {
    reveal(index, { detail: true });
}
function expand(stage: string): void {
    reveal(layer.value, { detail: true, stage });
}
function grid(target: { offset: number; layer: number }): void {
    inspect(target.offset, target.layer);
    details();
}
const model = computed(() => ({
    width: width.value,
    count: layers.value,
    vocab: vocab.value,
    heads: heads.value,
}));
</script>
<template>
    <section :hidden="mode !== 0">
        <WalkThrough
            :pass="current"
            :index="offset"
            :model="model"
            :ready="ready"
            :busy="busy"
            @example="example"
            @open="tutorial"
            @test="experiment"
        />
    </section>
    <div
        v-if="enabled"
        class="workspace"
        :class="{ tree: visible('tree'), detail: visible('inspector') }"
    >
        <aside
            :hidden="!visible('tree')"
            class="explorer pane"
            tabindex="-1"
            aria-label="Структура модели"
        >
            <LayerTimeline />
        </aside>
        <ModelGraph v-if="mode === resolve('network')" />
        <template v-else>
            <div class="document pane" tabindex="-1" role="region" aria-label="Запись вычислений">
                <div v-scale="zoom">
                    <section v-if="mode === 2">
                        <PassGrid
                            v-if="run?.passes.length"
                            :run="run"
                            :count="layers"
                            :offset="offset"
                            :layer="layer"
                            @inspect="grid"
                        />
                        <p v-else>
                            Запустите расчёт. Для каждого нового токена появится свой столбец.
                        </p>
                    </section>
                    <section v-else>
                        <FlowMap :pass="current" :layer="layer" :count="layers" @expand="expand" />
                        <RouteTable v-if="current" :pass="current" />
                        <p v-else>
                            Нажмите F10 для первого шага. Выберите операцию, чтобы увидеть её числа
                            и формулу.
                        </p>
                    </section>
                </div>
            </div>
            <aside
                :hidden="!visible('inspector')"
                class="inspector pane"
                tabindex="-1"
                aria-label="Инспектор слоя"
            >
                <InspectorPanel />
            </aside>
        </template>
    </div>
</template>
