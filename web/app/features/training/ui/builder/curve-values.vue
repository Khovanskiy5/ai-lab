<script setup lang="ts">
const { axis, rows, metric } = defineProps<{
    /** Название горизонтальной оси. */
    axis: string;
    /** Измеряемая величина. */
    metric: string;
    /** Подпись и ошибка для каждой точки кривой. */
    rows: { label: string; value: string }[];
}>();
</script>

<template>
    <details>
        <summary>Значения кривой</summary>
        <div class="numbers">
            <table>
                <thead>
                    <tr>
                        <th>{{ axis }}</th>
                        <th>{{ metric }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(entry, i) in rows" :key="i">
                        <td>{{ entry.label }}</td>
                        <td>{{ entry.value }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>

<style scoped>
.numbers {
    max-height: 220px;
    overflow: auto;
}
td,
th {
    text-align: right;
    padding: 2px 14px 2px 0;
    font-size: 14px;
}
</style>
