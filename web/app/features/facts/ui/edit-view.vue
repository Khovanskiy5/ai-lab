<script setup lang="ts">
import { computed, ref } from "vue";

import { groups } from "../model/experiment";
import { type Edit, number, probability, type Score } from "../model/results";

const { data } = defineProps<{
    /** Независимые проверки одной и той же правки. */
    data: Edit;
}>();
const metrics = {
    firstProbability: "Вероятность цели",
    secondProbability: "Вероятность соперника",
    gap: "Разрыв логитов",
    firstRank: "Ранг цели",
    secondRank: "Ранг соперника",
};
const metric = ref<keyof typeof metrics>("firstProbability");
const rollback = computed(() => Math.max(...data.rows.map((row) => row.rollback)));
function format(score: Score): string {
    const value = score[metric.value];
    if (metric.value.endsWith("Rank")) {
        return value.toLocaleString("ru-RU");
    }
    return metric.value.endsWith("Probability") ? probability(value) : number(value);
}
</script>
<template>
    <section>
        <h2>Цель {{ data.first }} против {{ data.second }} · слой {{ data.layer }}</h2>
        <p>
            Сила {{ data.strength }} ‰. Норма Фробениуса добавки: {{ number(data.norm) }}.
            Максимальное расхождение логитов после отката: <b>{{ number(rollback) }}</b
            >.
        </p>
        <label
            >Сравнить
            <select v-model="metric">
                <option v-for="(title, key) in metrics" :key="key" :value="key">{{ title }}</option>
            </select>
        </label>
        <div class="scroll" tabindex="0" role="region" aria-label="Эффект правки по фразам">
            <table>
                <thead>
                    <tr>
                        <th>Группа и фраза</th>
                        <th>До</th>
                        <th>С правкой</th>
                        <th>Лидер до → с правкой</th>
                        <th>Расстояние TV</th>
                        <th>Откат</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="row in data.rows" :key="row.prompt">
                        <th scope="row">{{ groups[row.group] }} · {{ row.prompt }}</th>
                        <td>{{ format(row.before) }}</td>
                        <td>{{ format(row.after) }}</td>
                        <td>{{ row.before.leader }} → {{ row.after.leader }}</td>
                        <td>{{ number(row.distance) }}</td>
                        <td>{{ number(row.rollback) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <p>
            TV — половина суммы абсолютных изменений вероятностей по всему словарю. Чем ближе к нулю
            на посторонних фразах, тем меньше побочный эффект. Откат — максимум |Δ логита| после
            снятия правки.
        </p>
        <details>
            <summary>Как искали слой и строили правку</summary>
            <p>
                Для каждого MLP измеряем разрыв «цель минус соперник» после и до MLP через финальную
                нормализацию и выходную проекцию. Автовыбор берёт наибольший по модулю средний сдвиг
                на учебных фразах. Это ориентир, а не доказательство места хранения факта.
            </p>
            <p>
                Ключ — средний вход выходной проекции MLP на последних позициях. Направление —
                разность строк выходной матрицы словаря. Добавляем масштабированное внешнее
                произведение их единичных векторов на всех позициях.
            </p>
            <ol>
                <li v-for="(shift, index) in data.shifts" :key="index">
                    Слой {{ index + 1 }}: {{ number(shift) }}
                </li>
            </ol>
        </details>
    </section>
</template>
<style scoped>
tbody th {
    min-inline-size: 12rem;
    white-space: normal;
    overflow-wrap: anywhere;
}
</style>
