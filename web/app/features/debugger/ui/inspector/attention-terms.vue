<script setup lang="ts">
import { computed, ref } from "vue";

import { percent, type Snapshot } from "../../../../contracts/trace";

const { data, head, masked, tokens, position } = defineProps<{
    /** Снимок тензоров выбранного слоя. */
    data: Snapshot;
    /** Номер выбранной головы, начиная с единицы. */
    head: number;
    /** Номер отключённой головы или ноль. */
    masked: number;
    /** Входные токены в порядке следования. */
    tokens: string[];
    /** Индекс выбранного источника ключа и значения. */
    position: number;
}>();
const emit = defineEmits<{ choose: [position: number] }>();
const channel = ref(0);
function n(value: number): string {
    return value.toLocaleString("ru-RU", { maximumSignificantDigits: 6 });
}
const total = computed(() =>
    data.weights?.reduce((sum, w, i) => sum + w * (data.v?.[i]?.[channel.value] ?? 0), 0),
);
</script>
<template>
    <h3>Как голова {{ head }} собирает результат</h3>
    <p>
        Запрос Q последней позиции сравнивается с каждым ключом K. Векторы Q и K уже учитывают
        позицию (RoPE). Ключи и значения группы {{ data.group }} общие для нескольких голов.
        Последняя позиция видит весь доступный текст, будущих фрагментов нет.
    </p>
    <label
        >Координата V
        <select v-model="channel">
            <option v-for="i in data.q?.length" :key="i" :value="i - 1">{{ i - 1 }}</option>
        </select></label
    >
    <div class="terms">
        <table>
            <thead>
                <tr>
                    <th>Источник</th>
                    <th>Q · K / √{{ data.q?.length }}</th>
                    <th>Вес</th>
                    <th>V[{{ channel }}]</th>
                    <th>Вес × V</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(w, i) in data.weights" :key="i" :class="{ selected: i === position }">
                    <th>
                        <button
                            type="button"
                            :aria-pressed="i === position"
                            @click="() => emit('choose', i)"
                        >
                            {{ i + 1 }} · {{ tokens[i] }}
                        </button>
                    </th>
                    <td>{{ n(data.logits?.[i] ?? 0) }}</td>
                    <td>{{ percent(w) }}</td>
                    <td>{{ n(data.v?.[i]?.[channel] ?? 0) }}</td>
                    <td>{{ n(w * (data.v?.[i]?.[channel] ?? 0)) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p>
        Softmax превращает оценки второго столбца в веса. Сумма последнего столбца:
        <b>{{ n(total ?? 0) }}</b
        >. На входе общей проекции: <b>{{ n(data.mixed?.[channel] ?? 0) }}</b
        >.
        {{
            head === masked
                ? "Эта голова отключена, поэтому вместо суммы передан ноль."
                : "Последние цифры могут отличаться из-за округления."
        }}
    </p>
</template>
<style scoped>
.terms {
    overflow: auto;
    max-height: 335px;
}
table {
    width: 100%;
    border-collapse: collapse;
    white-space: nowrap;
}
td,
th {
    padding: 6px;
    border-bottom: 1px solid var(--color-edge);
    text-align: right;
    font-size: 14px;
}
th:first-child {
    text-align: left;
}
.selected {
    background: var(--color-wash);
}
select {
    max-width: 180px;
}
</style>
