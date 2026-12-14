<script setup lang="ts">
import type { TrainingComparison } from "../../../../contracts/lab";
import type { Metric, Row } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";

const { rows, result, metric } = defineProps<{
    /** Результаты всех семи запусков. */
    result: TrainingComparison;
    /** Строки для текущего набора вариантов. */
    rows: Row[];
    /** Ошибка, показанная на графике. */
    metric: Metric;
}>();
const groups = { training: "Учебные", validation: "Проверочные", test: "Итоговый тест" };
function value(row: Row, index: number): string {
    const point = row.history[index];
    return point ? fmt(point[metric]) : "—";
}
</script>

<template>
    <details>
        <summary>Что именно получают модели?</summary>
        <p>
            Все тексты состоят из тех же слов. Переставляем существительные и глаголы, поэтому
            отдельные предложения могут совпадать, но целые тексты между наборами не повторяются.
            База и все варианты, кроме опыта с данными, учат только первую строку. На шаге восемь
            строк. Скорость обучения — 0,01. График показывает среднее значение −ln вероятности
            правильного следующего символа по всем позициям и строкам выбранного набора.
        </p>
        <details v-for="(name, key) in groups" :key="key">
            <summary>{{ name }} · {{ result[key].length }}</summary>
            <ol class="scroll">
                <li v-for="text in result[key]" :key="text">{{ text }}</li>
            </ol>
        </details>
    </details>
    <details>
        <summary>Таблица значений с графика</summary>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Шаг</th>
                        <th v-for="r in rows" :key="r.key">{{ r.label }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(_, i) in result.runs.base.history" :key="i">
                        <th scope="row">{{ i }}</th>
                        <td v-for="r in rows" :key="r.key">
                            {{ value(r, i) }}
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>

<style scoped src="../../styles/comparison.css"></style>
