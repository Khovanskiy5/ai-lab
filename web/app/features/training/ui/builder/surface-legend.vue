<script setup lang="ts">
import { format, LEVELS } from "../../model/surface";

defineProps<{
    /** Минимум ошибки на карте. */
    low: number;
    /** Максимум ошибки на карте. */
    high: number;
}>();
</script>
<template>
    <div class="legend">
        <span>{{ format(low) }}</span>
        <svg class="ramp" viewBox="0 0 7 1" preserveAspectRatio="none" aria-hidden="true">
            <rect
                v-for="n in LEVELS"
                :key="n"
                :x="n - 1"
                width="1"
                height="1"
                :fill="`var(--color-level-${n - 1})`"
            />
        </svg>
        <span>{{ format(high) }}</span>
    </div>
</template>
<style scoped>
.legend {
    display: flex;
    justify-content: space-between;
    font-size: 0.8125rem;
    color: var(--color-muted);
    gap: 8px;
    align-items: center;
    max-width: 338px;
    margin: 8px 0;
}
.ramp {
    display: flex;
    flex: 1;
    height: 9px;
}
</style>
