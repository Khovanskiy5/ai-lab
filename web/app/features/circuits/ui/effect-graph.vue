<script setup lang="ts">
import { computed, shallowRef, watch } from "vue";

import { percent } from "../../../contracts/trace";
import {
    type Audit,
    type Effect,
    type Intervention,
    number,
    signed,
    strongest,
} from "../model/results";
import RecoveryPath from "./recovery-path.vue";

const { data } = defineProps<{
    /** Результаты реальных отключений на неизменном входе. */
    data: Audit;
}>();
const groups = computed(() => [
    { name: "Позиция", rows: data.positions },
    { name: "Слой", rows: data.layers },
    { name: "Голова", rows: data.heads },
    { name: "Нейрон", rows: data.neurons },
]);
function label(name: string, index: number): string {
    const token = name === "Позиция" ? data.tokens[index - 1] : undefined;
    return `${name} ${String(index)} ${token ?? ""}`.trim();
}
function experiment(name: string, row: Intervention): { name: string; row: Effect } {
    return { name: label(name, row.index), row };
}
const nodes = computed(() =>
    groups.value.flatMap(({ name, rows }) => {
        const row = strongest(rows);
        return row ? [experiment(name, row)] : [];
    }),
);
const results = computed(() => [
    { name: "Без изменений", row: data.base },
    ...groups.value.flatMap(({ name, rows }) => rows.map((row) => experiment(name, row))),
    { name: "Оба отключены", row: data.joint },
    { name: "Нейрон восстановлен", row: data.restored },
]);
const choice = shallowRef<Effect>();
const selected = computed(() => choice.value ?? data.joint);
watch(
    () => data,
    () => {
        choice.value = data.joint;
    },
);
const head = computed(() => data.heads.find((item) => item.index === data.head)?.delta ?? 0);
const neuron = computed(() => data.neurons.find((item) => item.index === data.neuron)?.delta ?? 0);
function pair(): void {
    choice.value = data.joint;
}
function restore(): void {
    choice.value = data.restored;
}
</script>
<template>
    <section>
        <h2>Проверка на фразе «{{ data.prompt }}»</h2>
        <p>
            Без вмешательства: <b>{{ data.first }} · {{ percent(data.base.first) }}</b> против
            <b>{{ data.second }} · {{ percent(data.base.second) }}</b
            >. Разрыв логитов первого и второго: {{ signed(data.base.gap) }}.
        </p>
        <h3>Что сильнее всего меняет разрыв?</h3>
        <p>
            В каждой группе показан самый большой по модулю сдвиг. Минус — в пользу второго токена,
            плюс — первого. Выберите опыт, чтобы посмотреть результат.
        </p>
        <div class="effects">
            <button
                v-for="node in nodes"
                :key="node.name"
                type="button"
                :aria-pressed="selected === node.row"
                @click="() => (choice = node.row)"
            >
                {{ node.name }}<br /><b>Δ {{ signed(node.row.delta) }}</b>
            </button>
        </div>
        <div class="compare" aria-live="polite">
            <b
                >{{ results.find((item) => item.row === selected)?.name }} → лидер
                {{ selected.leader }}</b
            >
            <div>
                {{ data.first }}: {{ percent(data.base.first) }} → {{ percent(selected.first) }} ·
                {{ data.second }}: {{ percent(data.base.second) }} → {{ percent(selected.second) }}
            </div>
            <div>
                Разрыв: {{ number(data.base.gap) }} → {{ number(selected.gap) }} · Δ
                {{ signed(selected.delta) }}
            </div>
        </div>
        <p>
            Позиция — зануление одного эмбеддинга без удаления токена. Слой — пропуск блока на всех
            позициях. Стрелки обозначают независимые опыты, а не связи между компонентами.
        </p>
        <h3>
            Взаимодействие · слой {{ data.layer }}
            {{ data.automatic ? "(автовыбор по сдвигу разрыва)" : "(задан вручную)" }}
        </h3>
        <p>
            В последней позиции отдельно проверены все головы и восемь самых больших по модулю
            активаций MLP. Далее проверяем наиболее чувствительную пару из этих двух групп.
        </p>
        <div class="row">
            <button type="button" :aria-pressed="selected === data.joint" @click="pair">
                Отключить голову {{ data.head }} и нейрон № {{ data.neuron }} · Δ
                {{ signed(data.joint.delta) }}
            </button>
            <button type="button" :aria-pressed="selected === data.restored" @click="restore">
                Вернуть исходную активацию нейрона · Δ {{ signed(data.restored.delta) }}
            </button>
        </div>
        <p>
            Совместный сдвиг {{ signed(data.joint.delta) }}, сумма отдельных
            {{ signed(head + neuron) }}. Разница:
            <b>{{ signed(data.joint.delta - head - neuron) }}</b
            >. При отключённой голове восстановление нейрона меняет разрыв на
            {{ signed(data.restored.delta - head) }} относительно отключения одной головы.
        </p>
        <p>
            Это проверка на одном входе, а не доказательство единственной цепочки причин. Очень
            малые сдвиги могут быть численным шумом.
        </p>
        <RecoveryPath :data="data" />
        <details>
            <summary>Все измерения ({{ results.length }})</summary>

            <table>
                <thead>
                    <tr>
                        <th>Опыт</th>
                        <th>Лидер</th>
                        <th>{{ data.first }}</th>
                        <th>{{ data.second }}</th>
                        <th>Разрыв</th>
                        <th>Сдвиг</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="{ name, row } in results" :key="name">
                        <th scope="row">{{ name }}</th>
                        <td>{{ row.leader }}</td>
                        <td>{{ percent(row.first) }}</td>
                        <td>{{ percent(row.second) }}</td>
                        <td>{{ number(row.gap) }}</td>
                        <td>{{ signed(row.delta) }}</td>
                    </tr>
                </tbody>
            </table>
        </details>
    </section>
</template>
<style scoped>
.effects {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.5rem;
    padding-block-end: 1.25rem;
}
.effects button {
    position: relative;
}
.effects button::after {
    content: "↓";
    position: absolute;
    inset-block-start: 100%;
    inset-inline-start: 50%;
    color: var(--color-action);
    font-size: 1.25rem;
}
details {
    max-block-size: 30rem;
    overflow: auto;
}
table {
    inline-size: 100%;
    font-size: 0.875rem;
    text-align: start;
}
th,
td {
    padding: 0.375rem;
    text-align: start;
    border-block-end: 1px solid var(--color-edge);
}
@media (width <= 40rem) {
    .effects {
        grid-template-columns: 1fr 1fr;
        row-gap: 2rem;
    }
    .effects button::after {
        content: none;
    }
}
</style>
