<script setup lang="ts">
import { ref } from "vue";

import type { Result } from "../../model/builder";
import BuilderOptimizers from "./builder-optimizers.vue";
import BuilderPredictions from "./builder-predictions.vue";
import BuilderStages from "./builder-stages.vue";
import BuilderSurface from "./builder-surface.vue";
import BuilderWeights from "./builder-weights.vue";

const { result, ...status } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
    /** Запросы к модели временно недоступны. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();
const tabs = {
    predictions: "Прогнозы",
    stages: "Изменения по этапам",
    weights: "Все веса",
    surface: "Карта ошибки",
    comparison: "Сравнение",
};
const tab = ref<keyof typeof tabs>("predictions");
const stage = ref(0);
function request(options: Record<string, unknown>): void {
    emit("request", options);
}
</script>

<template>
    <section class="inspection">
        <div class="row modes" role="group" aria-label="Что изучить">
            <button
                v-for="(label, name) in tabs"
                :key="name"
                type="button"
                :aria-pressed="tab === name"
                @click="() => (tab = name)"
            >
                {{ label }}
            </button>
        </div>
        <BuilderPredictions v-if="tab === 'predictions'" :result="result" />
        <BuilderStages v-else-if="tab === 'stages'" v-model="stage" :result="result" />
        <BuilderWeights v-else-if="tab === 'weights'" :result="result" />
        <BuilderSurface
            v-else-if="tab === 'surface'"
            :surface="result.surface"
            :target="result.predictions[0]?.target ?? ''"
            :weights="result.probe.after"
            :disabled="status.disabled"
            @request="request"
        />
        <BuilderOptimizers v-else :result="result" :disabled="status.disabled" @request="request" />
    </section>
</template>

<style scoped>
.inspection {
    --color-table-line: var(--color-edge);
    --color-table-heading: var(--color-muted);
}
.modes {
    margin-bottom: 18px;
}
</style>
