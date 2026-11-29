#pragma once
#include "cof_rules.hpp"
namespace ep::cof::tuning::rules {
constexpr int MaxItemsPerReward = 250;
inline bool Chance(double value) { return std::isfinite(value) && value >= 0 && value <= 100; }
inline bool RewardMultiplier(double value) { return std::isfinite(value) && value >= 1 && value <= 25; }
inline bool ChargeSpeed(double value) { return std::isfinite(value) && value >= 0 && value <= 100; }  // 0 stops prophecies
inline float Probability(float base, double multiplier) {
    return static_cast<float>(std::clamp(static_cast<double>(base) * multiplier, 0.0, 1.0));
}
inline float RollCoefficient(float base, double multiplier) {
    return static_cast<float>(base * multiplier);
}
inline int RewardItems(int base, double multiplier) {
    if (base <= 0 || multiplier == 1) return base;
    return static_cast<int>(std::min<int64_t>(MaxItemsPerReward, std::llround(base * multiplier)));
}
// Native AddFavor computes a float delta, converts it to Int32, then adds it to
// current progress. Leave float rounding room; never overflow either operation.
inline int ChargeInput(int amount, double multiplier, double factor, int progress) {
    if (amount <= 0) return amount;
    if (!std::isfinite(factor) || factor <= 0 || progress < 0) return 0;
    const double room = std::max(0.0, static_cast<double>(INT32_MAX) - progress - 4096);
    const int64_t requested = std::llround(static_cast<double>(amount) * multiplier);
    const double bound = std::min<double>(INT32_MAX, std::floor(room / factor));
    return static_cast<int>(std::min(static_cast<double>(requested), bound));
}
inline bool AffixContext(int context) { return context == 0 || context == 4 || context == 5; }
// Charges a triggered prophecy spends. The game spends 1-6 by the charges it has (1, 2, 3 from 3, 4 from 11, 5 from 20,
// 6 from 30) and spawns its reward once for each charge spent. 0 keeps that; n spends up to n charges (never fewer than
// the game itself); 100 spends all of them.
inline bool SpendCharges(double value) { return std::isfinite(value) && value >= 0 && value <= 100 && value == std::floor(value); }
// How many more charges to spend after the game spent `spent` of `before`, leaving `left`; never more than are left.
inline int ExtraCharges(int before, int spent, int left, double setting) {
    if (!(setting > 0) || spent <= 0 || left <= 0 || before - spent != left) return 0;
    const int limit = setting >= 100 ? before : static_cast<int>(setting);
    return std::max(0, std::min(std::min(before, limit) - spent, left));
}
}
