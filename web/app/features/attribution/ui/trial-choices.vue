<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import type { Trial } from "../model/attribution";

defineProps<{
    /** Нейроны или признаки для повторного расчёта. */ trial: Trial;
    /** Расчёт недоступен. */ blocked: boolean;
}>();
const emit = defineEmits<{ choose: [index: number] }>();
</script>

<template>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Номер</th>
                    <th>Пик по модулю</th>
                    <th>В конце фразы</th>
                    <th v-if="trial.sae">Ненулевых позиций</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="item in trial.choices" :key="item.index">
                    <th>
                        <button
                            type="button"
                            :disabled="blocked"
                            :aria-pressed="item.index === trial.index"
                            @click="() => emit('choose', item.index)"
                        >
                            №{{ item.index }}
                        </button>
                    </th>
                    <td>{{ decimal(item.peak) }}</td>
                    <td>{{ decimal(item.last) }}</td>
                    <td v-if="trial.sae">{{ item.hits }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../../styles/tables.css"></style>
