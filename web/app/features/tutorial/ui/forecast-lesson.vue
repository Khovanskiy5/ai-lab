<script setup lang="ts">
import { computed } from "vue";

import { type Pass, percent } from "../../../contracts/trace";
import TermHint from "./term-hint.vue";

const { pass, guess } = defineProps<{
    /** Доступные результаты одного прохода. */
    pass: Pass | undefined;
    /** Размер выходного словаря. */
    vocab: number;
    /** Гипотеза пользователя. */
    guess: string;
    /** Номер прохода, начиная с нуля. */
    index: number;
}>();
const first = computed(() => pass?.layers.findIndex((l) => l.end?.rank === 1) ?? -1);
const target = computed(() => pass?.target);
const result = computed(() => pass?.layers.at(-1)?.end);
const answer = computed(() => guess.trim().toLowerCase());
</script>
<template>
    <h3>Почему модель выбрала этот фрагмент? <TermHint name="score" /></h3>
    <p>
        Модель оценивает {{ vocab.toLocaleString("ru-RU") }} возможных продолжений. Здесь она всегда
        выбирает самое вероятное, даже если его доля меньше 50 %. Все варианты вместе дают 100 %.
    </p>
    <template v-if="target && result">
        <p v-if="answer && index === 0">
            Ваш вариант: «{{ guess }}». Первый фрагмент модели: <b>{{ target }}</b
            >. Сравнивайте именно фрагмент, а не всё слово.
        </p>
        <div
            v-for="([token, p], i) of result.top"
            :key="i"
            class="weight"
            :title="`${token}: ${percent(p)}`"
        >
            <code>{{ token }}</code>
            <svg
                viewBox="0 0 1 1"
                preserveAspectRatio="none"
                width="100%"
                height="10"
                aria-hidden="true"
            >
                <rect :width="p" height="1" fill="var(--color-bar)" />
            </svg>
            <b>{{ percent(p) }}</b>
        </div>
        <p>
            Все остальные вместе:
            {{ percent(Math.max(0, 1 - result.top.reduce((sum, row) => sum + row[1], 0))) }}.
            Процент не измеряет правильность ответа.
        </p>
        <p v-if="first >= 0">
            Среди прогнозов на выходах слоёв фрагмент <code>{{ target }}</code> впервые занял первое
            место после слоя {{ first + 1 }}. Промежуточные оценки не являются решениями. Выбранный
            фрагмент добавляется к тексту, и расчёт повторяется.
        </p>
    </template>
    <p v-else>Завершите проход, чтобы проверить прогноз.</p>
</template>
