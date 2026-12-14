<script setup lang="ts">
import { computed } from "vue";

import { description, type Run } from "../../../../contracts/trace";
import { counterpart, type Moment } from "../../model/history";
import { leader, number } from "../../model/network";

const { source, step, comparison } = defineProps<{
    /** Ветка, шаги которой открыты на шкале. */
    source: Run;
    /** Этап с координатами, общими для обеих веток. */
    step: Moment;
    /** Другая запись в этой вкладке или текущий запуск. */
    comparison: Run | undefined;
}>();
const other = computed(() => (comparison ? counterpart(comparison, step) : undefined));
const changed = computed(
    () =>
        source.passes[step.offset]?.token_ids.join() !==
        comparison?.passes[step.offset]?.token_ids.join(),
);
const entries = computed(() => (comparison ? [source, comparison] : [source]));
</script>
<template>
    <div class="versions">
        <div v-for="(item, i) in entries" :key="i">
            <b>{{ i ? "Сравнение" : "На шкале" }} · {{ description(item) }}</b>
            <p>
                {{ item.prompt }}<mark>{{ item.text }}</mark>
            </p>
            <p v-if="!i">
                Лидер: {{ leader(step.reading) }} · длина {{ number(step.reading.norm) }}
            </p>
            <p v-else-if="other">Лидер: {{ leader(other) }} · длина {{ number(other.norm) }}</p>
            <p v-else>В другой ветке нет такого шага.</p>
        </div>
    </div>
    <p v-if="other && changed">
        Входные токены отличаются. Разница может быть связана с изменением контекста.
    </p>
</template>
<style scoped>
.versions {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 20rem), 1fr));
    gap: 0.75rem;
    margin-block: 0.75rem;
}
.versions > div {
    padding: 0.625rem;
    border: 1px solid var(--color-edge);
    border-radius: 0.5rem;
}
.versions p {
    margin-block: 0.25rem;
}
</style>
