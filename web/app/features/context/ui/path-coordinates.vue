<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import type { Paths } from "../model/context";
import { caption } from "../model/numbers";

defineProps<{
    /** Координаты путей по слоям. */ paths: Paths;
}>();
</script>

<template>
    <details>
        <summary>Координаты PCA и UMAP, расстояния, длины и углы по слоям</summary>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Слой</th>
                        <th>A · PCA</th>
                        <th>B · PCA</th>
                        <th>A · UMAP</th>
                        <th>B · UMAP</th>
                        <th>Расстояние</th>
                        <th>Длина A</th>
                        <th>Длина B</th>
                        <th>Угол</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="s in paths.steps" :key="s.layer">
                        <th>{{ caption(s.layer) }}</th>
                        <td>{{ paths.pca[0][s.layer]?.map(decimal).join("; ") }}</td>
                        <td>{{ paths.pca[1][s.layer]?.map(decimal).join("; ") }}</td>
                        <td>{{ paths.umap[0][s.layer]?.map(decimal).join("; ") }}</td>
                        <td>{{ paths.umap[1][s.layer]?.map(decimal).join("; ") }}</td>
                        <td>{{ decimal(paths.distances[s.layer] ?? 0) }}</td>
                        <td>{{ decimal(s.length_a) }}</td>
                        <td>{{ decimal(s.length_b) }}</td>
                        <td>{{ decimal(s.angle) }}°</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>

<style scoped src="../../../styles/tables.css"></style>

<style scoped>
details {
    margin-top: 14px;
}
</style>
