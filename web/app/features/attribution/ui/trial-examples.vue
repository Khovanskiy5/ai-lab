<script setup lang="ts">
import { computed } from "vue";

import { decimal } from "../../../contracts/lab";
import type { Trial } from "../model/attribution";
import TrialChoices from "./trial-choices.vue";

const order = defineModel<string>({ required: true });
const { trial } = defineProps<{
    /** Измеренные активации. */ trial: Trial;
    /** Новый расчёт недоступен. */ blocked: boolean;
}>();
const emit = defineEmits<{ choose: [index: number] }>();
function select(index: number): void {
    emit("choose", index);
}
const limit = 5;
const examples = computed(() => {
    let i = 0;
    const rows = trial.tokens.flatMap((tokens, text) =>
        tokens.map((token, position) => ({
            text,
            position,
            token,
            tokens,
            value: trial.distribution.values[i++] ?? 0,
        })),
    );
    if (order.value === "all") {
        return rows;
    }
    rows.sort((a, b) => (order.value === "high" ? b.value - a.value : a.value - b.value));
    return rows.slice(0, limit);
});
</script>

<template>
    <div class="row between">
        <h3>Примеры из выборки</h3>
        <label
            >Показать
            <select v-model="order">
                <option value="high">До 5 наибольших</option>
                <option value="low">До 5 наименьших</option>
                <option value="all">Все по порядку</option>
            </select>
        </label>
    </div>
    <p>
        Выделена измеренная позиция. На неё влияет только текст слева и сам токен. Знак ␣ обозначает
        пробел.
    </p>
    <div class="scroll">
        <table class="examples">
            <thead>
                <tr>
                    <th>Фраза · позиция</th>
                    <th>Контекст</th>
                    <th>Активация</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in examples" :key="`${row.text}-${row.position}`">
                    <th>{{ row.text + 1 }} · {{ row.position + 1 }}</th>
                    <td>
                        {{ row.tokens.slice(0, row.position).join("") }}<mark>{{ row.token }}</mark
                        >{{ row.tokens.slice(row.position + 1).join("") }}
                    </td>
                    <td>{{ decimal(row.value) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <details v-if="!trial.atlas">
        <summary>
            {{
                trial.sae
                    ? "Проверить другой признак словаря"
                    : "Нейроны с наибольшим пиком по модулю"
            }}
        </summary>
        <p>
            Нажмите номер для нового расчёта. Пик измерен на выборке, последняя позиция — на фразе
            для прогноза.
        </p>
        <TrialChoices :trial="trial" :blocked="blocked" @choose="select" />
    </details>
</template>

<style scoped src="../../../styles/tables.css"></style>

<style scoped src="../styles/fields.css"></style>

<style scoped>
details {
    margin-top: 14px;
}
.examples :nth-child(2) {
    text-align: left;
}
.examples :is(td, th):nth-child(2) {
    width: 65%;
}
</style>
