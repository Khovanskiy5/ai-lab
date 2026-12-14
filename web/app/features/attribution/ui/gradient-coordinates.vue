<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import type { Gradient } from "../model/attribution";

defineProps<{
    /** Производные по координатам входных векторов. */ gradient: Gradient;
}>();
</script>

<template>
    <details>
        <summary>Производные по отдельным координатам входа</summary>
        <p>
            Для каждой позиции показана координата с наибольшей по модулю производной. Произведение
            и интеграл в двух последних столбцах учитывают все координаты токена.
        </p>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Токен</th>
                        <th>Координата</th>
                        <th>Вход</th>
                        <th>Производная</th>
                        <th>Норма</th>
                        <th>Градиент × вход</th>
                        <th v-if="gradient.integrated">Интеграл</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(token, i) in gradient.tokens" :key="i">
                        <th>{{ i + 1 }} · {{ token }}</th>
                        <td>{{ gradient.peak_index[i] }}</td>
                        <td>{{ decimal(gradient.peak_input[i]!) }}</td>
                        <td>{{ decimal(gradient.peak_gradient[i]!) }}</td>
                        <td>{{ decimal(gradient.norm[i]!) }}</td>
                        <td>{{ decimal(gradient.product[i]!) }}</td>
                        <td v-if="gradient.integrated">
                            {{ decimal(gradient.integrated[i]!) }}
                        </td>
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
