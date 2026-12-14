<script setup lang="ts">
import { computed } from "vue";

import { type Pass, percent } from "../../../contracts/trace";
import TermHint from "./term-hint.vue";

const { pass } = defineProps<{
    /** Первый завершённый расчёт для исходной фразы. */
    pass: Pass;
}>();
const result = computed(() => pass.layers.at(-1)?.end);
const other = computed(() => result.value?.top.find(([text]) => text !== pass.target));
</script>
<template>
    <div class="choice">
        <template v-if="pass.target && result?.score !== undefined && other">
            <p>
                <b
                    >Первый фрагмент — <code>{{ pass.target }}</code> ({{
                        percent(result.score)
                    }}).</b
                >
                Следом шёл <code>{{ other[0] }}</code> ({{ percent(other[1]) }}). Здесь модель
                выбирает вариант с самой высокой вероятностью. Это прогноз продолжения, а не
                проверка факта.
                <TermHint name="score" />
            </p>
            <small
                >Знак ␣ означает пробел. Выберите фрагмент ниже, чтобы разобрать его по
                шагам.</small
            >
        </template>
    </div>
</template>
<style scoped>
.choice {
    margin-block-end: 1rem;
}
.choice p {
    color: var(--color-ink);
    font-size: 1rem;
    margin-block-end: 0.25rem;
}
</style>
