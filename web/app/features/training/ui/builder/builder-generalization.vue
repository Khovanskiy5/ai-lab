<script setup lang="ts">
import { computed, ref } from "vue";

import { conclusion, type Holdout } from "../../model/builder";
import { percent } from "../../model/numbers";
import BuilderCurve from "./builder-curve.vue";

const { test, history, count } = defineProps<{
    /** Результаты на отложенных парах и точность на обеих выборках. */
    test: Holdout;
    /** Ошибка на учебных парах. */
    history: number[];
    /** Размер учебной выборки. */
    count: number;
}>();
const showLoss = ref(false);
const metric = computed(() => (showLoss.value ? "Ошибка" : "Доля верных ответов"));
const bounds = computed(() => ({
    low: 0,
    high: showLoss.value ? Math.max(...history, ...test.loss) : 1,
}));
const groups = computed(() => [
    { name: "Обучение", size: count, accuracy: test.train_accuracy, loss: history },
    {
        name: "Проверка",
        size: test.predictions.length,
        accuracy: test.test_accuracy,
        loss: test.loss,
    },
]);
</script>

<template>
    <section>
        <div class="row between">
            <h3>Обобщение на новых парах</h3>
            <label
                ><input v-model="showLoss" type="checkbox" /> Показать ошибку −ln P вместо
                точности</label
            >
        </div>
        <p>
            Пары разделены один раз. Перестановки чисел остаются вместе. Модель учится только на
            первой части. Обе кривые рассчитаны без dropout на одних и тех же весах.
        </p>
        <div class="plots">
            <div v-for="group in groups" :key="group.name">
                <strong>{{ group.name }} · пар: {{ group.size }}</strong>
                <p>
                    Точность: {{ percent(group.accuracy[0]) }} →
                    {{ percent(group.accuracy.at(-1)) }}
                </p>
                <BuilderCurve
                    :axis="`${group.name} · шаг`"
                    :values="showLoss ? group.loss : group.accuracy"
                    :metric="metric"
                    :bounds="bounds"
                />
            </div>
        </div>
        <p aria-live="polite">
            <b>{{ conclusion(test) }}</b> Ориентир угадывания: {{ percent(1 / test.modulus) }}.
        </p>
        <small
            >Grokking — поздний устойчивый рост на проверке после запоминания учебных пар. За время
            опыта он может не появиться. Один скачок или один запуск не доказывает усвоения
            правила.</small
        >
    </section>
</template>

<style scoped>
.plots {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
    gap: 18px;
}
.plots > div {
    min-width: 0;
}
</style>
