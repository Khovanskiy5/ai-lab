<script setup lang="ts">
import { computed, ref } from "vue";

import type { LabData } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import AttentionCell from "./attention-cell.vue";

const { data } = defineProps<{
    /** Веса одной головы и подписи позиций. */
    data: LabData["matrix"];
}>();
const recipient = ref<number>();
const query = computed(() => recipient.value ?? data.tokens.length - 1);
const source = ref(0);
function select(row: number, column: number): void {
    recipient.value = row;
    source.value = column;
}
const weight = computed(() => data.matrix[query.value]?.[source.value] ?? 0);
</script>

<template>
    <p>
        Строка — кто получает данные. Столбец — откуда. Прочитайте строку слева направо: веса дают в
        сумме 100 %. Более насыщенный фон означает больший вес. Будущие позиции закрыты маской (×).
    </p>
    <p class="compare">
        №{{ query + 1 }} <code>{{ data.tokens[query] }}</code> ← №{{ source + 1 }}
        <code>{{ data.tokens[source] }}</code> ·
        {{ source > query ? "Будущее: недоступно" : percent(weight) }}. Это доля смешивания, не
        вероятность слова.
    </p>
    <div class="matrix">
        <table aria-label="Веса внимания между позициями">
            <thead>
                <tr>
                    <th scope="col">Получатель ↓</th>
                    <th v-for="(token, i) in data.tokens" :key="i" scope="col">
                        {{ i + 1 }} · {{ token }}
                    </th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(row, i) in data.matrix" :key="i">
                    <th scope="row">{{ i + 1 }} · {{ data.tokens[i] }}</th>
                    <td v-for="(w, j) in row" :key="j">
                        <AttentionCell
                            :row="i"
                            :column="j"
                            :amount="w"
                            :pressed="query === i && source === j"
                            @choose="() => select(i, j)"
                        />
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped>
.matrix {
    overflow: auto;
    max-block-size: 26.25rem;
}

th {
    position: sticky;
    inset-inline-start: 0;
    background: var(--color-paper);
    min-inline-size: 5rem;
    max-inline-size: 8.5rem;
    padding: 0.25rem;
}

thead th {
    inset-block-start: 0;
    inset-inline-start: auto;
    z-index: 1;
}
</style>
