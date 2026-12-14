<script setup lang="ts">
import type { Surface } from "../../model/builder";
import { format, shift } from "../../model/surface";

const { surface, offsets } = defineProps<{
    /** Карта ошибки. */
    surface: Surface;
    /** Смещения по вертикали сверху вниз. */
    offsets: number[];
}>();
</script>

<template>
    <details>
        <summary>Карта в числах</summary>
        <div class="heat-scroll">
            <table>
                <thead>
                    <tr>
                        <th>Δy / Δx</th>
                        <th v-for="dx in surface.offsets" :key="dx">{{ shift(dx) }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(row, i) in surface.losses" :key="i">
                        <th scope="row">{{ shift(offsets[i]) }}</th>
                        <td v-for="(v, j) in row" :key="j">{{ format(v) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>

<style scoped>
.heat-scroll {
    overflow-x: auto;
    padding: 4px;
}
td,
th {
    text-align: right;
    padding: 4px 8px;
    white-space: nowrap;
    font-size: 13px;
}
</style>
