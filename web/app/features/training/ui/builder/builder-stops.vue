<script setup lang="ts">
import type { Stage } from "../../model/builder";
import { fmt } from "../../model/numbers";

const index = defineModel<number>({ required: true });
defineProps<{
    /** Все остановки учебного прохода. */
    stages: Stage[];
}>();
</script>
<template>
    <div class="table-scroll">
        <table>
            <thead>
                <tr>
                    <th>Остановка</th>
                    <th>Форма</th>
                    <th>RMS</th>
                    <th>‖∂L/∂x‖</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(item, i) in stages" :key="i">
                    <th scope="row">
                        <button
                            type="button"
                            :aria-pressed="i === index"
                            @click="() => (index = i)"
                        >
                            {{ item.layer ? `${item.layer} · ` : "" }}{{ item.name }}
                        </button>
                    </th>
                    <td>{{ item.shape.join("×") }}</td>
                    <td>{{ fmt(item.rms) }}</td>
                    <td>{{ fmt(item.gradient) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<style scoped src="../../styles/inspection.css"></style>
