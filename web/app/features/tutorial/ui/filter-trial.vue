<script setup lang="ts">
import { computed, ref } from "vue";

import { percent } from "../../../contracts/trace";
import { filter } from "../model/playground";

const presets = [
    { title: "Только Top-K", count: 3, total: 100, minimum: 0 },
    { title: "Только Top-P", count: 0, total: 75, minimum: 0 },
    { title: "Только Min-P", count: 0, total: 100, minimum: 50 },
    { title: "Все вместе", count: 5, total: 90, minimum: 35 },
];
const limits = ref({ count: 5, total: 90, minimum: 35 });
const result = computed(() => filter(limits.value));
const hundred = 100;
</script>
<template>
    <h3>Какие слова останутся?</h3>
    <p>
        Учебная фраза «Ключи лежат …». Для наглядности заданы шесть вариантов с условными
        вероятностями, температура 1, без штрафа за повторы.
    </p>
    <div class="row">
        <button
            v-for="preset in presets"
            :key="preset.title"
            type="button"
            @click="() => (limits = { ...preset })"
        >
            {{ preset.title }}
        </button>
    </div>
    <div class="sliders">
        <label
            >Top-K: {{ limits.count || "все"
            }}<input v-model.number="limits.count" type="range" min="0" max="6" />Сначала берём
            лучшие. Их исходная доля — {{ result.pool }}&nbsp;%.</label
        >
        <label
            >Top-P: {{ limits.total / hundred
            }}<input v-model.number="limits.total" type="range" min="0" max="100" />Набираем
            {{ limits.total }} % от этой группы, включая слово на границе.</label
        >
        <label
            >Min-P: {{ limits.minimum / hundred
            }}<input v-model.number="limits.minimum" type="range" min="0" max="100" />Порог —
            {{ limits.minimum }} % от доли лидера, то есть
            {{ percent(result.threshold / hundred) }} в группе.</label
        >
    </div>
    <small class="mobile">Прокрутите таблицу вправо, чтобы увидеть расчёт порогов.</small>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Слово</th>
                    <th>До</th>
                    <th>Итог</th>
                    <th>Отбор</th>
                    <th>В группе</th>
                    <th>Накоплено</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in result.rows" :key="row.word">
                    <th scope="row">{{ row.word }}</th>
                    <td>{{ row.weight }} %</td>
                    <td>{{ row.reason ? "0 %" : percent(row.weight / result.mass) }}</td>
                    <td>{{ row.reason ? `Убрал ${row.reason}` : "Осталось" }}</td>
                    <td>{{ row.reason === "Top-K" ? "—" : percent(row.weight / result.pool) }}</td>
                    <td>{{ row.reason === "Top-K" ? "—" : percent(row.cumulative) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p>
        Осталось вариантов: <b>{{ result.count }}</b
        >. Их исходная доля — {{ result.mass }} %. Чтобы снова получить 100 %, делим каждую
        оставшуюся долю на {{ result.mass }} %. Например, для «дома»: 40 / {{ result.mass }} =
        {{ percent(40 / result.mass) }}.
    </p>
    <p>
        Top-K = 0 снимает ограничение. Top-P = 0 оставляет лидера. В реальном опыте при температуре
        0 модель сразу выбирает лучший вариант без этих фильтров.
    </p>
</template>
<style scoped>
.sliders {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
    gap: 1rem;
    margin-block: 1rem;
}
label {
    color: var(--color-ink);
}
input {
    display: block;
    inline-size: 100%;
    margin: 0.75rem 0;
}
.mobile {
    display: none;
}
@media (width <= 40rem) {
    .mobile {
        display: block;
    }
}
.scroll {
    overflow-x: auto;
}
table {
    inline-size: 100%;
    white-space: nowrap;
    font-size: 0.875rem;
}
th,
td {
    padding: 0.25rem;
    text-align: start;
    border-block-end: 1px solid var(--color-edge);
}
</style>
