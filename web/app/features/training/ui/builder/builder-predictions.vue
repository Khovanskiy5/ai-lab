<script setup lang="ts">
import { computed, ref } from "vue";

import type { Result } from "../../model/builder";
import { percent } from "../../model/numbers";

const { result } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
}>();
const isTest = ref(false);
const predictions = computed(() =>
    isTest.value && result.test ? result.test.predictions : result.predictions,
);
const count = computed(() => predictions.value.filter((p) => p.target === p.guess).length);
</script>

<template>
    <label v-if="result.test"
        ><input v-model="isTest" type="checkbox" /> Показать отложенные пары вместо учебных</label
    >
    <h3>Верно: {{ count }} из {{ predictions.length }}</h3>
    <p>
        Ответ с наибольшей вероятностью при текущих весах, без dropout. До обновления прогноз не
        меняется.
    </p>
    <div class="table-scroll">
        <table>
            <thead>
                <tr>
                    <th>Видимый контекст</th>
                    <th>Цель</th>
                    <th>Прогноз</th>
                    <th>P(цель)</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(item, i) in predictions" :key="i">
                    <td>{{ item.tokens.join(" ") }}</td>
                    <td>{{ item.target }}</td>
                    <td>
                        {{ item.guess }} ·
                        {{ item.guess === item.target ? "верно" : "мимо" }}
                    </td>
                    <td>{{ percent(item.probability) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../styles/inspection.css"></style>
