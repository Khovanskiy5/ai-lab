<script setup lang="ts">
import { computed, ref, shallowRef, watch } from "vue";

import type {
    LabRequest,
    LabSignal,
    TrainingComparison,
    TrainingOptions,
} from "../../../../contracts/lab";
import { changed, defaults, type Metric, rows, type Topic } from "../../model/comparison";
import ComparisonControls from "./comparison-controls.vue";
import ComparisonDetails from "./comparison-details.vue";
import ComparisonPlot from "./comparison-plot.vue";
import ComparisonSummary from "./comparison-summary.vue";
import ComparisonTopics from "./comparison-topics.vue";

const { signal, ...status } = defineProps<{
    /** Открыта вкладка сравнения. */
    active: boolean;
    /** Последнее сообщение лаборатории. */
    signal: LabSignal | undefined;
    /** Доступен запуск обучения. */
    ready: boolean;
    /** Идёт расчёт. */
    pending: boolean;
}>();
const emit = defineEmits<{ request: [request: LabRequest] }>();
const options = ref<TrainingOptions>({ ...defaults });
const result = shallowRef<TrainingComparison>();
const attempted = ref(false);
function calculate(): void {
    if (!status.ready) {
        return;
    }
    attempted.value = true;
    emit("request", { kind: "compare", ...options.value });
}
watch(
    () => status.active && status.ready,
    () => {
        if (status.active && status.ready && !attempted.value) {
            calculate();
        }
    },
    { immediate: true },
);
watch(
    () => signal,
    (message) => {
        if (message?.kind === "compare") {
            result.value = message.data;
        }
    },
);

const topic = ref<Topic>("all");
const metric = ref<Metric>("validation");
const shown = computed(() => (result.value ? rows(result.value, topic.value) : []));
const dirty = computed(() => result.value && changed(result.value.settings, options.value));
</script>

<template>
    <div class="comparison">
        <h3>Как не заучить текст наизусть?</h3>
        <p>
            Семь маленьких трансформеров учатся предсказывать следующий символ. Базовый видит один
            текст. В каждом опыте меняем одно условие и проверяем все модели на одних и тех же 16
            новых текстах.
            <b>Чем меньше ошибка, тем лучше.</b>
        </p>
        <ComparisonControls
            v-model="options"
            :ready="status.ready"
            :pending="status.pending"
            @calculate="calculate"
        />
        <p v-if="status.pending && status.active" role="status">
            Обучаем модели с нуля на этом компьютере…
        </p>
        <p v-else-if="dirty" role="status">
            Настройки изменились. Ниже пока показан предыдущий запуск.
        </p>
        <template v-if="result">
            <ComparisonTopics v-model="topic" :result="result" />
            <ComparisonPlot v-model="metric" :rows="shown" :best="result.runs.base.best" />
            <ComparisonSummary :rows="shown" :topic="topic" :result="result" />
            <ComparisonDetails :rows="shown" :result="result" :metric="metric" />
        </template>
    </div>
</template>

<style scoped>
.comparison {
    --color-table-line: var(--color-edge);
    --color-table-head: var(--color-paper);
    --color-table-highlight: var(--color-wash);
}
</style>
