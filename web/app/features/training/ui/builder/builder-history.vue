<script setup lang="ts">
import { computed } from "vue";

import { fmt, signed } from "../../model/numbers";
import BuilderCurve from "./builder-curve.vue";

const { history } = defineProps<{
    /** Ошибки модели без случайного отключения выходов. */
    history: number[];
}>();
const change = computed(() => {
    const last = history.at(-1);
    const previous = history[history.length - 2];
    return last === undefined || previous === undefined ? null : last - previous;
});
</script>

<template>
    <section>
        <div class="row between">
            <h3>Ошибка без dropout: {{ fmt(history.at(-1)) }}</h3>
            <span v-if="change !== null">За шаг: {{ signed(change) }}</span>
        </div>
        <p>
            Среднее −ln P(ответ) по учебным фразам. Чем меньше, тем лучше. Это не проверка на новых
            данных.
        </p>
        <BuilderCurve :values="history" axis="Шаг" />
    </section>
</template>
