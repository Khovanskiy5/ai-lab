<script setup lang="ts">
import { computed } from "vue";

import { type Diagnosis, number, probability } from "../model/results";

const { data } = defineProps<{
    /** Прогнозы одной пары, включая пропуск блока. */
    data: Diagnosis;
}>();
const comparison = computed(() => [
    { label: "Исходный прогноз", score: data.before },
    { label: `Без блока ${String(data.layer)}`, score: data.after },
]);
const path = computed(() =>
    data.steps.map((score, index) => ({
        label: index === 0 ? "Вход" : `Слой ${String(index)}`,
        score,
    })),
);
const tables = computed(() => [
    { title: "Проверка пропуском блока", rows: comparison.value },
    { title: "Линза на выходах блоков", rows: path.value },
]);
</script>
<template>
    <section>
        <h2>Прогноз для «{{ data.prompt }}» — {{ data.before.leader }}</h2>
        <p v-if="data.reference">
            Эталон: <b>{{ data.first }}</b
            >. Ошибочный вариант: {{ data.second }}. Оба заданы пользователем.
        </p>
        <p v-else>
            Эталон не задан. Показаны два лидера исходного прогноза без оценки правильности.
        </p>
        <p>
            Смена лидера словаря по слоям: <b>{{ data.changes.join(", ") || "нет" }}</b
            >. Смена знака разрыва пары: {{ data.pairChanges.join(", ") || "нет" }}.
        </p>
        <p>
            Расстояние TV при пропуске: {{ number(data.distance) }}. Максимум |Δ логита| после
            отката: <b>{{ number(data.rollback) }}</b
            >.
        </p>
        <p>
            Для каждого токена указаны ранг по всему словарю и вероятность. Разрыв — логит первого
            минус логит второго. Энтропия измерена в натах. Промежуточные прогнозы получены через
            финальную нормализацию и выходную проекцию.
        </p>
        <div
            v-for="table in tables"
            :key="table.title"
            class="scroll"
            tabindex="0"
            role="region"
            :aria-label="table.title"
        >
            <table>
                <caption>
                    {{
                        table.title
                    }}
                </caption>
                <thead>
                    <tr>
                        <th scope="col">Этап вычисления</th>
                        <th scope="col">Первый кандидат</th>
                        <th>{{ data.first }}</th>
                        <th>{{ data.second }}</th>
                        <th scope="col">Разрыв логитов</th>
                        <th>Энтропия</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="row in table.rows" :key="row.label">
                        <th scope="row">{{ row.label }}</th>
                        <td>{{ row.score.leader }}</td>
                        <td>
                            {{ row.score.firstRank }} ·
                            {{ probability(row.score.firstProbability) }}
                        </td>
                        <td>
                            {{ row.score.secondRank }} ·
                            {{ probability(row.score.secondProbability) }}
                        </td>
                        <td>{{ number(row.score.gap) }}</td>
                        <td>{{ number(row.score.entropy) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </section>
</template>
