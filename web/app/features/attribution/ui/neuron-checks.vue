<script setup lang="ts">
import { computed } from "vue";

import { decimal } from "../../../contracts/lab";
import { type Check, pairs } from "../model/microscope";

const { checks } = defineProps<{
    /** Новые примеры и контроли по порядку ввода. */ checks: Check[];
}>();
const rows = computed(() => pairs(checks));
const wins = computed(() => rows.value.filter((row) => row.difference > 0).length);
</script>
<template>
    <h3>Проверка на новых фразах · {{ wins }} из {{ rows.length }}</h3>
    <p>
        Столько раз модуль активации на последнем токене был больше слева, чем справа. Эти фразы не
        участвовали в обучении словаря или автоматическом выборе. Малое число пар не доказывает, что
        найден конкретный смысл.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Пример</th>
                    <th>Контроль</th>
                    <th>Разность модулей</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="{ left, right, difference } in rows" :key="left.text">
                    <td>
                        {{ left.text }}<br /><code>{{ left.token }}</code> ·
                        {{ decimal(left.activation) }}
                    </td>
                    <td>
                        {{ right.text }}<br /><code>{{ right.token }}</code> ·
                        {{ decimal(right.activation) }}
                    </td>
                    <td>{{ decimal(difference) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<style scoped src="../../../styles/tables.css"></style>
<style scoped>
h3 {
    margin-block-start: 1rem;
}
td,
th {
    text-align: start;
    white-space: normal;
}
</style>
