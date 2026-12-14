<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";
import type { Detail } from "../model/context";
import { change, signed } from "../model/numbers";

const { detail } = defineProps<{
    /** Отдельные замены внутри выбранного блока. */ detail: Detail;
}>();
const components = computed(() => [
    { name: "Без замены", value: detail.base },
    { name: "Выход блока", value: detail.block },
    { name: "Выход MLP", value: detail.mlp },
    { name: "Все головы", value: detail.attention },
    ...detail.heads.map((value, i) => ({ name: `Голова ${String(i + 1)}`, value })),
]);
</script>

<template>
    <h3>Слой {{ detail.layer }} · позиция {{ detail.position }} · отдельные замены</h3>
    <p>
        В каждой строке новый опыт. Для головы переносим её выход до смешивания в выходной проекции,
        для MLP — выход до прибавления к остаточному потоку. Эффекты не складываются: последующие
        вычисления нелинейны.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Замена</th>
                    <th>Вероятность {{ detail.source.leader }}</th>
                    <th>Изменение, п. п.</th>
                    <th>Место</th>
                    <th>Лидер</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in components" :key="row.name">
                    <th>{{ row.name }}</th>
                    <td>{{ percent(row.value.probability) }}</td>
                    <td>{{ signed(change(row.value, detail.base)) }}</td>
                    <td>{{ row.value.rank }}</td>
                    <td>{{ row.value.leader }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../../styles/tables.css"></style>
