<script setup lang="ts">
import { ref } from "vue";

import type { Inventory, LabKind, LabRequest, LabSignal } from "../../../contracts/lab";
import TrainingComparison from "../../training/ui/comparison/training-comparison.vue";
import OverfitLesson from "../../training/ui/overfit/overfit-lesson.vue";
import type { Observation } from "../model/experiment";
import ModelExperiment from "./model-experiment.vue";
import ParameterLesson from "./parameter-lesson.vue";
import TransformerTraining from "./transformer-training.vue";

defineProps<{
    /** Ответ на последний запрос лаборатории. */
    signal: LabSignal | undefined;
    /** Подсчёт параметров загруженной модели. */
    inventory: Inventory | undefined;
    /** Готовность модели и состояние текущего запроса. */
    status: { ready: boolean; pending: boolean; busy: boolean; error: string };
    /** Поддержка опыта на отложенных данных. */
    validation: boolean;
    /** Размеры загруженной модели. */
    limits: { count: number; heads: number };
}>();
const emit = defineEmits<{
    request: [request: LabRequest];
    observe: [selection: Observation];
}>();
const names = {
    weight: "Один вес",
    matrix: "Матрица внимания",
    space: "Векторы в 3D",
    scan: "Поиск влияния",
    train: "Свой трансформер",
    overfit: "Переобучение",
    compare: "Сравнить обучение",
};
const lesson = new URLSearchParams(location.search).get("lesson");
const kind = ref<LabKind>(lesson === "overfit" || lesson === "compare" ? lesson : "weight");

function train(): void {
    kind.value = "train";
}
function observe({ layer, neuron, text }: Observation): void {
    emit("observe", { layer, neuron, text });
}

function request(payload: LabRequest): void {
    emit("request", payload);
}
function overfit(): void {
    kind.value = "overfit";
}
defineExpose({ train });
</script>

<template>
    <section :hidden="kind !== 'weight'"><ParameterLesson :inventory="inventory" /></section>
    <section>
        <h2>Проверить на модели</h2>
        <nav class="row" aria-label="Опыты с моделью">
            <button
                v-for="(name, key) of names"
                :key="key"
                type="button"
                :disabled="status.pending"
                :aria-pressed="kind === key"
                @click="() => (kind = key)"
            >
                {{ name }}
            </button>
        </nav>
        <p v-if="status.busy">Завершите или остановите текущий запуск отладчика.</p>
        <p v-if="status.pending && kind !== 'compare'" role="status">
            Идёт расчёт на этом компьютере…
        </p>
        <p v-else-if="status.error" role="alert">{{ status.error }}</p>
        <div :hidden="kind !== 'compare'">
            <TrainingComparison
                :active="kind === 'compare'"
                :signal="signal"
                :ready="status.ready"
                :pending="status.pending"
                @request="request"
            />
        </div>
        <div :hidden="kind !== 'overfit'">
            <OverfitLesson
                :signal="signal"
                :live="validation"
                :ready="status.ready"
                :pending="status.pending"
                @request="request"
            />
        </div>
        <div :hidden="kind !== 'train'">
            <TransformerTraining
                :signal="signal"
                :ready="status.ready"
                :pending="status.pending"
                @overfit="overfit"
                @request="request"
            />
        </div>
        <ModelExperiment
            :kind="kind"
            :signal="status.pending || status.error ? undefined : signal"
            :limits="limits"
            :ready="status.ready"
            @request="request"
            @observe="observe"
        />
    </section>
</template>

<style scoped>
nav {
    margin: 0.875rem 0;
}
</style>
