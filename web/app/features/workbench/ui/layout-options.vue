<script setup lang="ts">
import { useTemplateRef } from "vue";

import { areas, clamp, limits, type Panel, profiles } from "../model/layout";
import { studio } from "../model/studio";

const { layout, preset, visible, toggle } = studio();
const dialog = useTemplateRef<HTMLDialogElement>("preferences");
const amount = 24;
function adjust(panel: Panel, delta: number): void {
    layout[panel] = clamp(panel, layout[panel] + delta);
}
function show(): void {
    dialog.value?.showModal();
}
function close(): void {
    dialog.value?.close();
}
function reset(): void {
    preset("research");
}
</script>
<template>
    <button type="button" @click="show">
        Вид<span class="profile"> · {{ profiles[layout.profile] }}</span>
    </button>
    <dialog ref="preferences" aria-label="Вид рабочей среды">
        <div class="row between">
            <h2>Рабочая среда</h2>
            <button type="button" @click="close">Готово</button>
        </div>
        <p>Профиль меняет раскладку, но не расчёт. В браузере сохраняются только настройки вида.</p>
        <div class="row options">
            <button
                v-for="(name, key) in profiles"
                :key="key"
                type="button"
                :aria-pressed="layout.profile === key"
                @click="() => preset(key)"
            >
                {{ name }}
            </button>
        </div>
        <div v-for="area in areas" :key="area" class="size">
            <button type="button" :aria-pressed="visible(area)" @click="() => toggle(area)">
                {{ limits[area].label }}
            </button>
            <button
                type="button"
                :aria-label="`Уменьшить: ${limits[area].label}`"
                @click="() => adjust(area, -amount)"
            >
                −
            </button>
            <input
                v-model.number="layout[area]"
                type="range"
                :min="limits[area].min"
                :max="limits[area].max"
                :aria-label="`Размер: ${limits[area].label}`"
            />
            <button
                type="button"
                :aria-label="`Увеличить: ${limits[area].label}`"
                @click="() => adjust(area, amount)"
            >
                +
            </button>
            <span>{{ layout[area] }} px</span>
        </div>
        <p>
            Фактические размеры ограничены окном. F6 — сменить область, Esc — выйти из режима
            концентрации.
        </p>
        <button type="button" @click="reset">Сбросить раскладку</button>
    </dialog>
</template>
<style scoped>
.size {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    align-items: center;
    margin-block: 0.5rem;
}
.size button:first-child {
    min-inline-size: 9rem;
}
.size input {
    min-inline-size: 4rem;
    flex: 1;
}
@media (width <= 40rem) {
    .profile {
        display: none;
    }
}
</style>
