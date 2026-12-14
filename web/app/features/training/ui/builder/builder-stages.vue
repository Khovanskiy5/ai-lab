<script setup lang="ts">
import { computed } from "vue";

import type { Result } from "../../model/builder";
import BuilderStops from "./builder-stops.vue";
import BuilderVector from "./builder-vector.vue";

const index = defineModel<number>({ required: true });
const { result } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
}>();
const stage = computed(() => result.stages[index.value]);
const tokens = computed(() => result.predictions[0]?.tokens ?? []);
function back(): void {
    index.value--;
}
function next(): void {
    index.value++;
}
</script>

<template>
    <h3>Последняя позиция первой фразы: «{{ tokens.join(" ") }}»</h3>
    <p>
        {{
            result.phase === "built"
                ? "Пробный проход без dropout."
                : "Запись учебного прохода до обновления весов."
        }}
        Выберите остановку. Форма — фразы × позиции с дополнением × координаты. RMS —
        среднеквадратичное значение вектора, ‖∂L/∂x‖ — длина его градиента.
    </p>
    <div class="debug-grid">
        <BuilderStops v-model="index" :stages="result.stages" />
        <div v-if="stage">
            <div class="row between">
                <button type="button" :disabled="!index" @click="back">Назад</button>
                <strong>{{ index + 1 }} / {{ result.stages.length }} · {{ stage.name }}</strong>
                <button type="button" :disabled="index + 1 >= result.stages.length" @click="next">
                    Дальше
                </button>
            </div>
            <BuilderVector :stage="stage" :tokens="tokens" />
        </div>
    </div>
</template>

<style scoped>
.debug-grid {
    display: grid;
    gap: 18px;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    align-items: start;
}
.debug-grid > * {
    min-width: 0;
}
@media (max-width: 940px) {
    .debug-grid {
        grid-template-columns: minmax(0, 1fr);
        gap: 14px;
    }
}
</style>
