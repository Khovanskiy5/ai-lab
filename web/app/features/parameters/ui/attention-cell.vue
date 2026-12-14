<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";

const { row, column, amount } = defineProps<{
    /** Получатель. */
    row: number;
    /** Источник. */
    column: number;
    /** Доля внимания до масштабирования цвета. */
    amount: number;
    /** Ячейка выбрана. */
    pressed: boolean;
}>();
const emit = defineEmits<{ choose: [] }>();
function choose(): void {
    emit("choose");
}
const title = computed(() => {
    const reading = column > row ? "закрыто" : percent(amount);
    return `Строка ${String(row + 1)}, столбец ${String(column + 1)}: ${reading}`;
});
</script>
<template>
    <button type="button" :aria-pressed="pressed" :title="title" @click="choose" @focus="choose">
        <svg>
            <rect
                width="100%"
                height="100%"
                fill="var(--color-bar)"
                :opacity="Math.sqrt(amount) * 0.3"
            />
        </svg>
        <span>{{ column > row ? "×" : percent(amount) }}</span>
    </button>
</template>
<style scoped>
button {
    inline-size: 100%;
    font-size: 1rem;
    white-space: nowrap;
    position: relative;
    background: var(--color-paper);
}

svg {
    position: absolute;
    inset: 0;
    inline-size: 100%;
    block-size: 100%;
    pointer-events: none;
}

span {
    position: relative;
}

button[aria-pressed="true"] {
    outline: 2px solid var(--color-ink);
    outline-offset: -2px;
}
</style>
