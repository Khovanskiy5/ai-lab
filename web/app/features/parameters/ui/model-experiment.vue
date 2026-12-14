<script setup lang="ts">
import { computed, ref, shallowRef, watch } from "vue";

import type { LabKind, LabRequest, LabSignal, WeightResult } from "../../../contracts/lab";
import { examples } from "../../debugger/model/examples";
import { type Baseline, type Observation, type Settings } from "../model/experiment";
import AttentionMatrix from "./attention-matrix.vue";
import EmbeddingSpace from "./embedding-space.vue";
import ExperimentForm from "./experiment-form.vue";
import InfluenceReport from "./influence-report.vue";
import WeightReport from "./weight-report.vue";

const { kind, signal, limits } = defineProps<{
    /** Выбранная вкладка. */
    kind: LabKind;
    /** Последний ответ лаборатории. */
    signal: LabSignal | undefined;
    /** Диапазоны выбора слоёв и голов. */
    limits: { count: number; heads: number };
    /** Доступность запроса. */
    ready: boolean;
}>();
const emit = defineEmits<{ request: [request: LabRequest]; observe: [target: Observation] }>();
const settings = ref<Settings>({
    prompt: examples[0].prompt,
    layer: 23,
    head: 1,
    automatic: true,
    row: 842,
    column: 1647,
    factor: 0,
});
const submitted = shallowRef<Settings>();
const baseline = shallowRef<Baseline>();
const version = ref(0);
watch(
    () => signal,
    () => {
        version.value += 1;
    },
);
const output = computed(() => (signal?.kind === kind ? signal : undefined));
function request(): void {
    if (kind === "train" || kind === "compare" || kind === "overfit") {
        return;
    }
    submitted.value = { ...settings.value };
    emit("request", { kind, ...submitted.value });
}
function pin({ row, column, activation }: WeightResult): void {
    if (submitted.value === undefined) {
        return;
    }
    const { layer, prompt } = submitted.value;
    Object.assign(settings.value, { automatic: false, layer, row, column });
    baseline.value = { prompt, layer, row, column, activation };
}
function observe(target: Observation): void {
    emit("observe", target);
}
const caption = computed(() => {
    const selection = submitted.value;
    if (selection === undefined) {
        return "";
    }
    const items = [`Результат для «${selection.prompt}»`];
    if (kind !== "space") {
        items.push(`слой ${String(selection.layer)}`);
    }
    if (kind === "matrix") {
        items.push(`голова ${String(selection.head)}`);
    }
    return items.join(" · ");
});
</script>

<template>
    <div class="experiment">
        <template
            v-if="kind === 'weight' || kind === 'space' || kind === 'matrix' || kind === 'scan'"
        >
            <ExperimentForm
                v-model="settings"
                :kind="kind"
                :limits="limits"
                :ready="ready"
                @calculate="request" />
            <template v-if="output && submitted">
                <hr />
                <p>{{ caption }}. Настройки выше применяются при следующем расчёте.</p>
                <WeightReport
                    v-if="output.kind === 'weight'"
                    :weight="output.data"
                    :submitted="submitted"
                    :baseline="baseline"
                    @pin="pin"
                    @observe="observe"
                />
                <AttentionMatrix
                    v-if="output.kind === 'matrix'"
                    :key="version"
                    :data="output.data"
                />
                <EmbeddingSpace v-if="output.kind === 'space'" :key="version" :data="output.data" />
                <InfluenceReport v-if="output.kind === 'scan'" :scan="output.data" /> </template
        ></template>
    </div>
</template>

<style scoped>
.experiment :deep(.report) {
    inline-size: 100%;
    font-size: 1rem;
    text-align: end;
    border-collapse: collapse;
}

.experiment :deep(.report :is(th, td)) {
    padding: 0.5rem;
    border-block-end: 1px solid var(--color-edge);
}

.experiment :deep(.report th) {
    position: sticky;
    inset-block-start: 0;
    background: var(--color-paper);
}

.experiment :deep(.report td:last-child) {
    max-inline-size: 9rem;
}

.experiment :deep(.report tr:focus-within) {
    background: var(--color-wash);
}

@media (hover: hover) {
    .experiment :deep(.report tr:hover) {
        background: var(--color-wash);
    }
}
</style>
