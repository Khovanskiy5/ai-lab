<script setup lang="ts">
import { computed } from "vue";

import type { Inventory } from "../../../contracts/lab";

const { inventory } = defineProps<{
    /** Реальные размеры частей загруженной модели. */
    inventory: Inventory;
}>();
const total = computed(() => Object.values(inventory).reduce((sum, size) => sum + size, 0));
const labels = {
    embedding: "Словарь: запись токена и чтение ответа",
    attention: "Внимание: связи между позициями",
    mlp: "MLP: преобразование внутри позиции",
    norm: "Нормализация: масштаб координат",
};
</script>

<template>
    <details>
        <summary>Где лежат {{ total.toLocaleString("ru-RU") }} параметров этой Qwen?</summary>
        <div v-for="(title, key) in labels" :key="key" class="group">
            <span>{{ title }}</span
            ><b>{{ inventory[key].toLocaleString("ru-RU") }}</b>
        </div>
        <p>
            Подсчёт по загруженной модели. Таблица словаря общая для входа и выхода, поэтому
            учитывается один раз. Внимание, MLP и нормализация посчитаны по всем слоям. Один
            параметр не равен одному знанию.
        </p>
    </details>
</template>

<style scoped>
.group {
    display: flex;
    justify-content: space-between;
    gap: 0.875rem;
    padding: 0.5rem 0;
    border-block-end: 1px solid var(--color-edge);
}

.group b {
    white-space: nowrap;
}

summary {
    font-size: 1rem;
}
</style>
