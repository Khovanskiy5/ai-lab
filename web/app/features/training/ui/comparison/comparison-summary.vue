<script setup lang="ts">
import { computed } from "vue";

import type { TrainingComparison } from "../../../../contracts/lab";
import { percent } from "../../../../contracts/trace";
import { labels as names, type Row, type Topic } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";
import { entry } from "../../model/plot";

const { rows, result, topic } = defineProps<{
    /** Результаты всех семи запусков. */
    result: TrainingComparison;
    /** Строки для текущего набора вариантов. */
    rows: Row[];
    /** Выбранное условие сравнения. */
    topic: Topic;
}>();
const labels = computed(() => names(result.settings));
const lowest = computed(() =>
    rows.reduce(
        (left, right) => (left.final.validation <= right.final.validation ? left : right),
        entry(rows, 0),
    ),
);
function symbol(value: string): string {
    return value === " " ? "␣" : value;
}
</script>

<template>
    <h3 class="summary">Что получилось после обучения</h3>
    <p v-if="topic === 'size'">
        Минимум ошибки проверки: у маленькой модели на шаге {{ result.runs.small.best }}, у базовой
        — {{ result.runs.base.best }}, у большой — {{ result.runs.large.best }}. Сопоставьте эти
        шаги с моментом, когда учебная ошибка почти исчезает.
    </p>
    <p v-else-if="topic === 'all'">
        Среди выбранных весов самая низкая ошибка на проверке у варианта «{{ lowest.label }}»:
        <b>{{ fmt(lowest.final.validation) }}</b
        >. Сравните с последним столбцом ошибок на независимом тесте.
    </p>
    <p v-else>
        Итоговая ошибка на новых тестовых текстах: у базы
        <b>{{ fmt(result.runs.base.test) }}</b
        >, у варианта «{{ labels[topic] }}» — <b>{{ fmt(result.runs[topic].test) }}</b
        >.
    </p>
    <p>
        У всех вариантов берём последние веса, кроме ранней остановки. Итоговый тест — ещё 16
        текстов, которые не использовали ни для обучения, ни для выбора шага. Эти результаты не
        зависят от ползунка.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Вариант</th>
                    <th>Параметров</th>
                    <th>Шаг минимума проверки</th>
                    <th>Взяли шаг</th>
                    <th>Проверка</th>
                    <th>Итоговый тест</th>
                    <th>После «кот б»</th>
                    <th>Шанс «е»</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="r in rows" :key="r.key">
                    <th scope="row">{{ r.label }}</th>
                    <td>{{ r.parameters.toLocaleString("ru-RU") }}</td>
                    <td>{{ r.best }}</td>
                    <td>{{ r.selected }}</td>
                    <td>{{ fmt(r.final.validation) }}</td>
                    <td>
                        <b>{{ fmt(r.test) }}</b>
                    </td>
                    <td>«{{ symbol(r.final.prediction) }}»</td>
                    <td>{{ percent(r.final.correct) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p>
        В первом проверочном тексте после «кот б» нужна «е». Знак ␣ означает пробел. Один символ не
        отражает качество всей модели. Это один запуск с зерном
        {{ result.settings.seed }}: поменяйте его и проверьте, повторится ли результат.
    </p>
</template>

<style scoped>
.summary {
    margin-top: 24px;
}
</style>
<style scoped src="../../styles/comparison.css"></style>
