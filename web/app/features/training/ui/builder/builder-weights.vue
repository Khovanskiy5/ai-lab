<script setup lang="ts">
import type { Result } from "../../model/builder";
import { fmt } from "../../model/numbers";

const { result } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
}>();
</script>

<template>
    <h3>Тензоры модели</h3>
    <p>
        Длины всех чисел тензора как одного вектора. Градиенты появляются во второй фазе, изменения
        — в третьей. Нумерация блоков в коде начинается с нуля.
    </p>
    <div class="table-scroll">
        <table>
            <thead>
                <tr>
                    <th>Имя</th>
                    <th>Форма</th>
                    <th>Чисел</th>
                    <th>‖Вес‖</th>
                    <th>‖Градиент‖</th>
                    <th>‖Изменение‖</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="t in result.tensors" :key="t.name">
                    <td>{{ t.name }}</td>
                    <td>{{ t.shape.join("×") }}</td>
                    <td>{{ fmt(t.count) }}</td>
                    <td>{{ fmt(t.norm) }}</td>
                    <td>{{ fmt(t.gradient) }}</td>
                    <td>{{ fmt(t.change) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../styles/inspection.css"></style>
