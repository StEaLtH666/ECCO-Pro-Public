#pragma once

// ECCO R1: the two durable records of the Universal Recovery Manager (URM), schema 2 (contract S-001 and S-002, R1_CONTRACT 8.1 and 8.2) and the small
// records' preference keys (S-003 .. S-006, S-017).
//
//   FallbackProfileV2   112 bytes, tag ecco_fallback_profile_v2: the RAW register values the owner reviewed and SAVED. Written only by an
//                       owner-authorised Save; never by a lease, the URM, a tool or a recovery event; never a default, never an interpretation.
//   RecoveryRecordV2    128 bytes, tag ecco_failback_state_v2: the latch (a record that is not CLEAR), the FROM vector, the step journal and the
//                       persistent counters. Committed BEFORE the first write of an episode.
//
// PURE and STANDALONE like ecco_fallback_profile.h (whose helpers it replicates, bit for bit, rather than include: the FB-A header stays included by
// no production file; registry/tests/test_profile_v2_parity.py proves the replicas equal the FB-A mirror): no ESPHome, no storage, no clock, no globals. Every record is written field by field, little-endian, by the constexpr encoders below (never by hashing the
// in-memory struct) and carries an FNV-1a-64 binding over a domain string followed by the stored bytes before the binding. A V1 reader treats any other
// schema under a V1 tag as corrupt; V2 uses NEW tags, V1 records stay untouched for rollback and nothing is migrated automatically (the owner saves V2).
//
// The executable specification is registry/fallback_profile_v2.py (byte for byte); registry/tests/test_profile_v2_parity.py proves equality on golden
// bytes, random records and every defect, and pins the new preference keys.

#include <array>
#include <cstddef>
#include <cstdint>
#include <type_traits>

#include "ecco_r1_contract.h"

namespace ecco_r1 {

static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, "the R1 records assume a little-endian target");

// ---------------------------------------------------------------------------------------------------------------------
// Replicas of the FB-A helpers (ecco_fallback_profile.h): FNV-1a-64 for the content bindings, FNV-1 32-bit for the preference keys, little-endian codecs
// ---------------------------------------------------------------------------------------------------------------------
constexpr uint64_t FNV1A64_OFFSET_BASIS = 0xCBF29CE484222325ULL;
constexpr uint64_t FNV1A64_PRIME = 0x100000001B3ULL;
constexpr uint32_t FNV1_32_OFFSET_BASIS = 0x811C9DC5u;
constexpr uint32_t FNV1_32_PRIME = 0x01000193u;

constexpr uint64_t fnv1a64_step(uint64_t hash, uint8_t byte) { return (hash ^ byte) * FNV1A64_PRIME; }
template<size_t N> constexpr uint64_t fnv1a64_literal(uint64_t hash, const char (&s)[N]) {
  for (size_t i = 0; i + 1 < N; i++) hash = fnv1a64_step(hash, (uint8_t) s[i]);
  return hash;
}
constexpr uint32_t tag_key_fnv1_32(const char *tag) {
  uint32_t hash = FNV1_32_OFFSET_BASIS;
  for (; *tag != '\0'; tag++) {
    hash *= FNV1_32_PRIME;
    hash ^= (uint8_t) *tag;
  }
  return hash;
}
static_assert(fnv1a64_literal(FNV1A64_OFFSET_BASIS, "foobar") == 0x85944171F73967E8ULL, "FNV-1a-64 known answer ('foobar')");
static_assert(tag_key_fnv1_32("foobar") == 0x31F0B262u, "FNV-1 32 known answer ('foobar')");

template<size_t N> constexpr void put_le(std::array<uint8_t, N> &b, size_t off, uint64_t v, size_t width) {
  for (size_t i = 0; i < width; i++) b[off + i] = (uint8_t) ((v >> (8 * i)) & 0xFF);
}
template<size_t N> constexpr uint64_t get_le(const std::array<uint8_t, N> &b, size_t off, size_t width) {
  uint64_t v = 0;
  for (size_t i = 0; i < width; i++) v |= (uint64_t) b[off + i] << (8 * i);
  return v;
}

// The load result of a durable record (the numbers of ecco_fallback::RecordLoad) and the profile classes (ecco_fallback::ProfileClass): same numbers.
enum RecordLoadR1 : uint8_t { RL_OK = 0, RL_ABSENT = 1, RL_WRONG_SIZE = 2, RL_READ_ERROR = 3, RL_STORAGE_UNAVAILABLE = 4 };
enum ProfileClassR1 : uint8_t { PC_UNREADABLE = 0, PC_NOT_CAPTURED = 1, PC_CORRUPT = 2, PC_CORRUPT_DOMAIN = 3, PC_INVALIDATED = 4, PC_VALID = 5 };

// ---------------------------------------------------------------------------------------------------------------------
// The durable tags of the R1 records (the preference key is the FNV-1 32-bit hash of the tag) are NOT declared in this pure header yet: a durable tag
// declared in firmware/include is counted by the FB-A collision inventory and by the scope chain, so the eight R1 tags (ecco_fallback_profile_v2,
// ecco_failback_provision_v2, ecco_failback_state_v2, ecco_recovery_ring_v2, ecco_gentle_lease_v2, ecco_inhibit_v1, ecco_urm_settings_v1,
// ecco_planned_stop_v1) are declared together with the firmware wiring that commits them and with the chain entry that accounts for them. Until then the
// tags and their keys live in registry/fallback_profile_v2.py and registry/ecco_entity_contract.json and are pinned and collision-checked by
// registry/tests/test_profile_v2_parity.py.
// ---------------------------------------------------------------------------------------------------------------------

// ---------------------------------------------------------------------------------------------------------------------
// FallbackProfileV2: 112 bytes
// ---------------------------------------------------------------------------------------------------------------------
constexpr uint32_t PROFILE_V2_MAGIC = 0x45434650u;  // 'ECFP'
constexpr uint16_t PROFILE_V2_SCHEMA = 2;
constexpr uint16_t PROFILE_V2_SIZE = 112;
constexpr size_t PROFILE_V2_BOUND_BYTES = 104;  // the binding covers stored bytes [0, 104)
constexpr uint16_t PROFILE_V2_FLAG_INVALIDATED = 0x0001;
constexpr uint16_t PROFILE_V2_KNOWN_FLAGS = PROFILE_V2_FLAG_INVALIDATED;
constexpr uint16_t kNormalCurrentMinA = 120;  // register 230 as a SAVED value (the declared normal current O): 120..185 A in steps of 5
constexpr uint16_t kNormalCurrentMaxA = 185;
constexpr uint16_t kTouPowerMinW = 500;        // E1 domain, unchanged from V1
constexpr uint16_t kTouPowerMaxW = 8000;
constexpr uint16_t kSocMax = 100;              // targets are 0..100 with NO minimum other than 0 (owner decision of 12 Dec, message 3)

struct FallbackProfileV2 {
  uint32_t magic;           // 0   PROFILE_V2_MAGIC
  uint16_t schema;          // 4   2
  uint16_t size;            // 6   112
  uint32_t generation;      // 8   >= 1, strictly rising across V1 and V2
  uint32_t captured_epoch;  // 12  0 if the clock was not trusted
  uint16_t flags;           // 16  bit0 INVALIDATED
  uint16_t reg244;          // 18  E1: must be 2
  uint16_t reg256_261[6];   // 20  E1: 500..8000
  uint16_t reg268_273[6];   // 32  E1: 0..100 (the owner's targets, saved as set)
  uint16_t reg274_279[6];   // 44  E1: 0 or 1 (mode bits 0)
  uint16_t reg232;          // 56  CTX (bit 0)
  uint16_t reg243;          // 58  CTX
  uint16_t reg248;          // 60  CTX (bit 0)
  uint16_t reg250_255[6];   // 62  CTX
  uint16_t reg230;          // 74  E1-directional: the declared normal current, 120..185 A in steps of 5
  uint16_t reg245;          // 76  INFO
  uint16_t reg247;          // 78  INFO
  uint16_t reg210;          // 80  INFO (shown, never written)
  uint16_t reg211;          // 82  INFO
  uint32_t save_nonce;      // 84  low 32 bits of the review id the owner confirmed
  uint8_t reserved[16];     // 88  must be 0
  uint64_t binding;         // 104 FNV-1a-64 over ECCO-FALLBACK-PROFILE-v2 and bytes [0, 104)
};
static_assert(sizeof(FallbackProfileV2) == 112, "FallbackProfileV2 must be exactly 112 bytes");
static_assert(offsetof(FallbackProfileV2, generation) == 8 && offsetof(FallbackProfileV2, flags) == 16 && offsetof(FallbackProfileV2, reg256_261) == 20 &&
                  offsetof(FallbackProfileV2, reg268_273) == 32 && offsetof(FallbackProfileV2, reg274_279) == 44 && offsetof(FallbackProfileV2, reg232) == 56 &&
                  offsetof(FallbackProfileV2, reg250_255) == 62 && offsetof(FallbackProfileV2, reg230) == 74 && offsetof(FallbackProfileV2, reg210) == 80 &&
                  offsetof(FallbackProfileV2, save_nonce) == 84 && offsetof(FallbackProfileV2, reserved) == 88 && offsetof(FallbackProfileV2, binding) == 104,
              "FallbackProfileV2 field offsets");
static_assert(std::is_trivially_copyable<FallbackProfileV2>::value && std::is_standard_layout<FallbackProfileV2>::value, "profile V2 is a plain record");

using ProfileV2Bytes = std::array<uint8_t, PROFILE_V2_SIZE>;

constexpr ProfileV2Bytes encode_profile_v2(const FallbackProfileV2 &p) {
  ProfileV2Bytes b{};
  put_le(b, offsetof(FallbackProfileV2, magic), p.magic, 4);
  put_le(b, offsetof(FallbackProfileV2, schema), p.schema, 2);
  put_le(b, offsetof(FallbackProfileV2, size), p.size, 2);
  put_le(b, offsetof(FallbackProfileV2, generation), p.generation, 4);
  put_le(b, offsetof(FallbackProfileV2, captured_epoch), p.captured_epoch, 4);
  put_le(b, offsetof(FallbackProfileV2, flags), p.flags, 2);
  put_le(b, offsetof(FallbackProfileV2, reg244), p.reg244, 2);
  for (size_t i = 0; i < 6; i++) {
    put_le(b, offsetof(FallbackProfileV2, reg256_261) + 2 * i, p.reg256_261[i], 2);
    put_le(b, offsetof(FallbackProfileV2, reg268_273) + 2 * i, p.reg268_273[i], 2);
    put_le(b, offsetof(FallbackProfileV2, reg274_279) + 2 * i, p.reg274_279[i], 2);
    put_le(b, offsetof(FallbackProfileV2, reg250_255) + 2 * i, p.reg250_255[i], 2);
  }
  put_le(b, offsetof(FallbackProfileV2, reg232), p.reg232, 2);
  put_le(b, offsetof(FallbackProfileV2, reg243), p.reg243, 2);
  put_le(b, offsetof(FallbackProfileV2, reg248), p.reg248, 2);
  put_le(b, offsetof(FallbackProfileV2, reg230), p.reg230, 2);
  put_le(b, offsetof(FallbackProfileV2, reg245), p.reg245, 2);
  put_le(b, offsetof(FallbackProfileV2, reg247), p.reg247, 2);
  put_le(b, offsetof(FallbackProfileV2, reg210), p.reg210, 2);
  put_le(b, offsetof(FallbackProfileV2, reg211), p.reg211, 2);
  put_le(b, offsetof(FallbackProfileV2, save_nonce), p.save_nonce, 4);
  for (size_t i = 0; i < 16; i++) put_le(b, offsetof(FallbackProfileV2, reserved) + i, p.reserved[i], 1);
  put_le(b, offsetof(FallbackProfileV2, binding), p.binding, 8);
  return b;
}

constexpr FallbackProfileV2 decode_profile_v2(const ProfileV2Bytes &b) {
  FallbackProfileV2 p{};
  p.magic = (uint32_t) get_le(b, offsetof(FallbackProfileV2, magic), 4);
  p.schema = (uint16_t) get_le(b, offsetof(FallbackProfileV2, schema), 2);
  p.size = (uint16_t) get_le(b, offsetof(FallbackProfileV2, size), 2);
  p.generation = (uint32_t) get_le(b, offsetof(FallbackProfileV2, generation), 4);
  p.captured_epoch = (uint32_t) get_le(b, offsetof(FallbackProfileV2, captured_epoch), 4);
  p.flags = (uint16_t) get_le(b, offsetof(FallbackProfileV2, flags), 2);
  p.reg244 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg244), 2);
  for (size_t i = 0; i < 6; i++) {
    p.reg256_261[i] = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg256_261) + 2 * i, 2);
    p.reg268_273[i] = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg268_273) + 2 * i, 2);
    p.reg274_279[i] = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg274_279) + 2 * i, 2);
    p.reg250_255[i] = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg250_255) + 2 * i, 2);
  }
  p.reg232 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg232), 2);
  p.reg243 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg243), 2);
  p.reg248 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg248), 2);
  p.reg230 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg230), 2);
  p.reg245 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg245), 2);
  p.reg247 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg247), 2);
  p.reg210 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg210), 2);
  p.reg211 = (uint16_t) get_le(b, offsetof(FallbackProfileV2, reg211), 2);
  p.save_nonce = (uint32_t) get_le(b, offsetof(FallbackProfileV2, save_nonce), 4);
  for (size_t i = 0; i < 16; i++) p.reserved[i] = (uint8_t) get_le(b, offsetof(FallbackProfileV2, reserved) + i, 1);
  p.binding = get_le(b, offsetof(FallbackProfileV2, binding), 8);
  return p;
}

constexpr char PROFILE_V2_BINDING_DOMAIN[] = "ECCO-FALLBACK-PROFILE-v2";
static_assert(sizeof(PROFILE_V2_BINDING_DOMAIN) - 1 == 24, "profile V2 binding domain is 24 bytes, no NUL");

constexpr uint64_t profile_v2_binding(const FallbackProfileV2 &p) {
  const ProfileV2Bytes b = encode_profile_v2(p);
  uint64_t h = fnv1a64_literal(FNV1A64_OFFSET_BASIS, PROFILE_V2_BINDING_DOMAIN);
  for (size_t i = 0; i < PROFILE_V2_BOUND_BYTES; i++) h = fnv1a64_step(h, b[i]);
  return h;
}
constexpr FallbackProfileV2 seal_profile_v2(FallbackProfileV2 p) {
  p.binding = profile_v2_binding(p);
  return p;
}

// The E1 domain (checked at SAVE, so the owner sees a refusal before anything is stored; never a clamp, never a default). CTX and INFO are unconstrained.
constexpr bool normal_current_valid(uint16_t a) { return a >= kNormalCurrentMinA && a <= kNormalCurrentMaxA && a % 5u == 0u; }
constexpr bool profile_v2_domain_valid(const FallbackProfileV2 &p) {
  if (p.reg244 != 2 || !normal_current_valid(p.reg230)) return false;
  for (size_t i = 0; i < 6; i++) {
    if (p.reg256_261[i] < kTouPowerMinW || p.reg256_261[i] > kTouPowerMaxW) return false;
    if (p.reg268_273[i] > kSocMax) return false;
    if (p.reg274_279[i] > 1) return false;  // bits 0-1 in {0,1} and mode bits 0: the word is 0 or 1
  }
  return true;
}

enum ProfileV2Defect : uint8_t {
  PV2_DEFECT_NONE = 0,
  PV2_DEFECT_MAGIC = 1,
  PV2_DEFECT_SCHEMA = 2,
  PV2_DEFECT_SIZE = 3,
  PV2_DEFECT_BINDING = 4,
  PV2_DEFECT_RESERVED = 5,
  PV2_DEFECT_FLAGS = 6,
  PV2_DEFECT_GENERATION = 7,
  PV2_DEFECT_DOMAIN = 8,
};

constexpr uint8_t profile_v2_defect(const FallbackProfileV2 &p) {
  if (p.magic != PROFILE_V2_MAGIC) return PV2_DEFECT_MAGIC;
  if (p.schema != PROFILE_V2_SCHEMA) return PV2_DEFECT_SCHEMA;
  if (p.size != PROFILE_V2_SIZE) return PV2_DEFECT_SIZE;
  if (p.binding != profile_v2_binding(p)) return PV2_DEFECT_BINDING;
  for (size_t i = 0; i < 16; i++) {
    if (p.reserved[i] != 0) return PV2_DEFECT_RESERVED;
  }
  if ((p.flags & (uint16_t) ~PROFILE_V2_KNOWN_FLAGS) != 0) return PV2_DEFECT_FLAGS;
  if (p.generation == 0) return PV2_DEFECT_GENERATION;
  if (!profile_v2_domain_valid(p)) return PV2_DEFECT_DOMAIN;
  return PV2_DEFECT_NONE;
}

// The class of the stored profile, in the V1 class numbers (ProfileClassR1): 0 UNREADABLE 1 NOT_CAPTURED 2 CORRUPT 3 CORRUPT_DOMAIN 4 INVALIDATED 5 VALID.
constexpr uint8_t classify_profile_v2(uint8_t load, const FallbackProfileV2 &p) {
  if (load == RL_ABSENT) return PC_NOT_CAPTURED;
  if (load == RL_WRONG_SIZE) return PC_CORRUPT;
  if (load != RL_OK) return PC_UNREADABLE;
  const uint8_t d = profile_v2_defect(p);
  if (d == PV2_DEFECT_DOMAIN) return PC_CORRUPT_DOMAIN;
  if (d != PV2_DEFECT_NONE) return PC_CORRUPT;
  return (p.flags & PROFILE_V2_FLAG_INVALIDATED) ? (uint8_t) PC_INVALIDATED : (uint8_t) PC_VALID;
}

// ---------------------------------------------------------------------------------------------------------------------
// RecoveryRecordV2: 128 bytes
// ---------------------------------------------------------------------------------------------------------------------
constexpr uint32_t RECOVERY_V2_MAGIC = 0x45434642u;  // 'ECFB'
constexpr uint16_t RECOVERY_V2_SCHEMA = 2;
constexpr uint16_t RECOVERY_V2_SIZE = 128;
constexpr size_t RECOVERY_V2_BOUND_BYTES = 120;  // the binding covers stored bytes [0, 120)
constexpr uint8_t RECOVERY_V2_KNOWN_FLAGS = (uint8_t) (kFlagLeasePreempted | kFlagApplyCommitted | kFlagDivergenceRebootUsed | kFlagF4Emergency | kFlagPlannedStopOwed);

struct RecoveryRecordV2 {
  uint32_t magic;               // 0   RECOVERY_V2_MAGIC
  uint16_t schema;              // 4   2
  uint16_t size;                // 6   128
  uint8_t state;                // 8   RecordState (V1 codes)
  uint8_t reason;               // 9   RecoveryReason
  uint8_t result;               // 10  RecoveryResult
  uint8_t flags;                // 11  V1: 0x01 0x02 0x04; V2: 0x08 f4 emergency, 0x10 planned stop owed
  uint32_t event_seq;           // 12  monotonic, preserved by CLEAR
  uint32_t event_epoch;         // 16  0 if the clock was not trusted
  uint32_t profile_generation;  // 20  0 iff no profile is bound
  uint8_t apply_attempts;       // 24
  uint8_t verify_mismatches;    // 25
  uint16_t from_244;            // 26  the FROM vector, written once per episode
  uint16_t from_256_261[6];     // 28
  uint16_t from_268_279[12];    // 40
  uint64_t profile_binding;     // 64  0 iff no profile is bound
  uint16_t from_230;            // 72
  uint16_t from_232;            // 74
  uint8_t f4_slots;             // 76  bit i = slot i + 1 had its Grid bit cleared by F4 in this episode
  uint8_t feature_mask;         // 77  kFeature*
  uint8_t last_step;            // 78  the step journal: index of the last completed R3 step
  uint8_t fault_code;           // 79  one reason code of the most significant held-back item
  uint32_t held_back_mask;      // 80  bit 0 r230, 1 r244, 2..7 source slot 1..6, 8..13 power slot 1..6, 14..19 target slot 1..6
  uint16_t latched_ceiling_w;   // 84  the ceiling in force when the episode began (never reset to 11000 by a boot)
  uint16_t unexplained_changes; // 86  persistent count (FW-095)
  uint16_t last_step_reg;       // 88
  uint16_t last_step_readback;  // 90
  uint8_t mode_at_event;        // 92  0 PROTECT_ONLY, 1 FULL
  uint8_t reserved0[3];         // 93  must be 0
  uint8_t reserved1[24];        // 96  must be 0
  uint64_t binding;             // 120 FNV-1a-64 over ECCO-FAILBACK-STATE-v2 and bytes [0, 120)
};
static_assert(sizeof(RecoveryRecordV2) == 128, "RecoveryRecordV2 must be exactly 128 bytes");
static_assert(offsetof(RecoveryRecordV2, state) == 8 && offsetof(RecoveryRecordV2, event_seq) == 12 && offsetof(RecoveryRecordV2, apply_attempts) == 24 &&
                  offsetof(RecoveryRecordV2, from_244) == 26 && offsetof(RecoveryRecordV2, from_256_261) == 28 && offsetof(RecoveryRecordV2, from_268_279) == 40 &&
                  offsetof(RecoveryRecordV2, profile_binding) == 64 && offsetof(RecoveryRecordV2, from_230) == 72 && offsetof(RecoveryRecordV2, f4_slots) == 76 &&
                  offsetof(RecoveryRecordV2, held_back_mask) == 80 && offsetof(RecoveryRecordV2, latched_ceiling_w) == 84 &&
                  offsetof(RecoveryRecordV2, last_step_reg) == 88 && offsetof(RecoveryRecordV2, mode_at_event) == 92 && offsetof(RecoveryRecordV2, reserved0) == 93 &&
                  offsetof(RecoveryRecordV2, reserved1) == 96 && offsetof(RecoveryRecordV2, binding) == 120,
              "RecoveryRecordV2 field offsets");
static_assert(std::is_trivially_copyable<RecoveryRecordV2>::value && std::is_standard_layout<RecoveryRecordV2>::value, "recovery record V2 is a plain record");

using RecoveryV2Bytes = std::array<uint8_t, RECOVERY_V2_SIZE>;

constexpr RecoveryV2Bytes encode_recovery_v2(const RecoveryRecordV2 &s) {
  RecoveryV2Bytes b{};
  put_le(b, offsetof(RecoveryRecordV2, magic), s.magic, 4);
  put_le(b, offsetof(RecoveryRecordV2, schema), s.schema, 2);
  put_le(b, offsetof(RecoveryRecordV2, size), s.size, 2);
  put_le(b, offsetof(RecoveryRecordV2, state), s.state, 1);
  put_le(b, offsetof(RecoveryRecordV2, reason), s.reason, 1);
  put_le(b, offsetof(RecoveryRecordV2, result), s.result, 1);
  put_le(b, offsetof(RecoveryRecordV2, flags), s.flags, 1);
  put_le(b, offsetof(RecoveryRecordV2, event_seq), s.event_seq, 4);
  put_le(b, offsetof(RecoveryRecordV2, event_epoch), s.event_epoch, 4);
  put_le(b, offsetof(RecoveryRecordV2, profile_generation), s.profile_generation, 4);
  put_le(b, offsetof(RecoveryRecordV2, apply_attempts), s.apply_attempts, 1);
  put_le(b, offsetof(RecoveryRecordV2, verify_mismatches), s.verify_mismatches, 1);
  put_le(b, offsetof(RecoveryRecordV2, from_244), s.from_244, 2);
  for (size_t i = 0; i < 6; i++) put_le(b, offsetof(RecoveryRecordV2, from_256_261) + 2 * i, s.from_256_261[i], 2);
  for (size_t i = 0; i < 12; i++) put_le(b, offsetof(RecoveryRecordV2, from_268_279) + 2 * i, s.from_268_279[i], 2);
  put_le(b, offsetof(RecoveryRecordV2, profile_binding), s.profile_binding, 8);
  put_le(b, offsetof(RecoveryRecordV2, from_230), s.from_230, 2);
  put_le(b, offsetof(RecoveryRecordV2, from_232), s.from_232, 2);
  put_le(b, offsetof(RecoveryRecordV2, f4_slots), s.f4_slots, 1);
  put_le(b, offsetof(RecoveryRecordV2, feature_mask), s.feature_mask, 1);
  put_le(b, offsetof(RecoveryRecordV2, last_step), s.last_step, 1);
  put_le(b, offsetof(RecoveryRecordV2, fault_code), s.fault_code, 1);
  put_le(b, offsetof(RecoveryRecordV2, held_back_mask), s.held_back_mask, 4);
  put_le(b, offsetof(RecoveryRecordV2, latched_ceiling_w), s.latched_ceiling_w, 2);
  put_le(b, offsetof(RecoveryRecordV2, unexplained_changes), s.unexplained_changes, 2);
  put_le(b, offsetof(RecoveryRecordV2, last_step_reg), s.last_step_reg, 2);
  put_le(b, offsetof(RecoveryRecordV2, last_step_readback), s.last_step_readback, 2);
  put_le(b, offsetof(RecoveryRecordV2, mode_at_event), s.mode_at_event, 1);
  for (size_t i = 0; i < 3; i++) put_le(b, offsetof(RecoveryRecordV2, reserved0) + i, s.reserved0[i], 1);
  for (size_t i = 0; i < 24; i++) put_le(b, offsetof(RecoveryRecordV2, reserved1) + i, s.reserved1[i], 1);
  put_le(b, offsetof(RecoveryRecordV2, binding), s.binding, 8);
  return b;
}

constexpr RecoveryRecordV2 decode_recovery_v2(const RecoveryV2Bytes &b) {
  RecoveryRecordV2 s{};
  s.magic = (uint32_t) get_le(b, offsetof(RecoveryRecordV2, magic), 4);
  s.schema = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, schema), 2);
  s.size = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, size), 2);
  s.state = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, state), 1);
  s.reason = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, reason), 1);
  s.result = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, result), 1);
  s.flags = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, flags), 1);
  s.event_seq = (uint32_t) get_le(b, offsetof(RecoveryRecordV2, event_seq), 4);
  s.event_epoch = (uint32_t) get_le(b, offsetof(RecoveryRecordV2, event_epoch), 4);
  s.profile_generation = (uint32_t) get_le(b, offsetof(RecoveryRecordV2, profile_generation), 4);
  s.apply_attempts = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, apply_attempts), 1);
  s.verify_mismatches = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, verify_mismatches), 1);
  s.from_244 = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, from_244), 2);
  for (size_t i = 0; i < 6; i++) s.from_256_261[i] = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, from_256_261) + 2 * i, 2);
  for (size_t i = 0; i < 12; i++) s.from_268_279[i] = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, from_268_279) + 2 * i, 2);
  s.profile_binding = get_le(b, offsetof(RecoveryRecordV2, profile_binding), 8);
  s.from_230 = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, from_230), 2);
  s.from_232 = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, from_232), 2);
  s.f4_slots = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, f4_slots), 1);
  s.feature_mask = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, feature_mask), 1);
  s.last_step = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, last_step), 1);
  s.fault_code = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, fault_code), 1);
  s.held_back_mask = (uint32_t) get_le(b, offsetof(RecoveryRecordV2, held_back_mask), 4);
  s.latched_ceiling_w = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, latched_ceiling_w), 2);
  s.unexplained_changes = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, unexplained_changes), 2);
  s.last_step_reg = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, last_step_reg), 2);
  s.last_step_readback = (uint16_t) get_le(b, offsetof(RecoveryRecordV2, last_step_readback), 2);
  s.mode_at_event = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, mode_at_event), 1);
  for (size_t i = 0; i < 3; i++) s.reserved0[i] = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, reserved0) + i, 1);
  for (size_t i = 0; i < 24; i++) s.reserved1[i] = (uint8_t) get_le(b, offsetof(RecoveryRecordV2, reserved1) + i, 1);
  s.binding = get_le(b, offsetof(RecoveryRecordV2, binding), 8);
  return s;
}

constexpr char RECOVERY_V2_BINDING_DOMAIN[] = "ECCO-FAILBACK-STATE-v2";
static_assert(sizeof(RECOVERY_V2_BINDING_DOMAIN) - 1 == 22, "recovery V2 binding domain is 22 bytes, no NUL");

constexpr uint64_t recovery_v2_binding(const RecoveryRecordV2 &s) {
  const RecoveryV2Bytes b = encode_recovery_v2(s);
  uint64_t h = fnv1a64_literal(FNV1A64_OFFSET_BASIS, RECOVERY_V2_BINDING_DOMAIN);
  for (size_t i = 0; i < RECOVERY_V2_BOUND_BYTES; i++) h = fnv1a64_step(h, b[i]);
  return h;
}
constexpr RecoveryRecordV2 seal_recovery_v2(RecoveryRecordV2 s) {
  s.binding = recovery_v2_binding(s);
  return s;
}

// The CLEAR record carries ONLY the two persistent counters: event_seq (the episode counter the owner's actions bind to) and unexplained_changes.
constexpr RecoveryRecordV2 recovery_v2_clear_record(uint32_t event_seq, uint16_t unexplained_changes) {
  RecoveryRecordV2 s{};
  s.magic = RECOVERY_V2_MAGIC;
  s.schema = RECOVERY_V2_SCHEMA;
  s.size = RECOVERY_V2_SIZE;
  s.state = RS_CLEAR;
  s.event_seq = event_seq;
  s.unexplained_changes = unexplained_changes;
  return seal_recovery_v2(s);
}

enum RecoveryV2Defect : uint8_t {
  RV2_DEFECT_NONE = 0,
  RV2_DEFECT_MAGIC = 1,
  RV2_DEFECT_SCHEMA = 2,   // schema != 2 under the v2 tag is corruption, never a migration
  RV2_DEFECT_SIZE = 3,
  RV2_DEFECT_BINDING = 4,
  RV2_DEFECT_RESERVED = 5,
  RV2_DEFECT_CODES = 6,    // state, reason, result or mode out of range, or flags outside the known bits
  RV2_DEFECT_INVARIANT = 7,
  RV2_DEFECT_DOMAIN = 8,   // the FROM vector or the latched ceiling is out of domain
};

constexpr bool recovery_v2_from_all_zero(const RecoveryRecordV2 &s) {
  if (s.from_244 != 0 || s.from_230 != 0 || s.from_232 != 0) return false;
  for (size_t i = 0; i < 6; i++) {
    if (s.from_256_261[i] != 0) return false;
  }
  for (size_t i = 0; i < 12; i++) {
    if (s.from_268_279[i] != 0) return false;
  }
  return true;
}

// FROM as read live before an episode: 244 in {0, 2}, powers 500..8000 (a power of 0 is never stored: the live table is in domain at capture), targets
// 0..100, source words 0 or 1 (a live word with other bits makes the episode PROTECT-only and BLOCKED, so it is never stored as FROM).
constexpr bool recovery_v2_from_domain_valid(const RecoveryRecordV2 &s) {
  if (!(s.from_244 == 0 || s.from_244 == 2)) return false;
  for (size_t i = 0; i < 6; i++) {
    if (s.from_256_261[i] < kTouPowerMinW || s.from_256_261[i] > kTouPowerMaxW) return false;
    if (s.from_268_279[i] > kSocMax) return false;
    if (s.from_268_279[6 + i] > 1) return false;
  }
  return true;
}

constexpr bool recovery_result_latched(uint8_t r) {
  return r == RE_PREEMPTED_ONLY || r == RE_PREEMPTED_NO_PROFILE || r == RE_ALREADY_AT_PROFILE || r == RE_APPLIED_VERIFIED ||
         r == RE_PROTECTED_ONLY_BLOCKED_RAISE || r == RE_PROTECTED_COMPLETE || r == RE_PROTECTED_PARTIAL;
}
constexpr bool recovery_result_blocked(uint8_t r) {
  return (r >= RE_BLOCKED_LEASE_RESTORE_LOCKED && r <= RE_PROTECTED_ONLY_BLOCKED_RAISE) || (r >= RE_PROTECTED_PARTIAL && r <= RE_DURABLE_LOST);
}

// Cross-field invariants of a V2 recovery record.
constexpr bool recovery_v2_invariants_hold(const RecoveryRecordV2 &s) {
  const bool committed = (s.flags & kFlagApplyCommitted) != 0;
  if ((s.profile_generation == 0) != (s.profile_binding == 0)) return false;       // a profile is bound or none is
  if (recovery_v2_from_all_zero(s) == committed) return false;                      // FROM is stored exactly when the apply was committed
  if (committed && (s.profile_generation == 0 || !recovery_v2_from_domain_valid(s))) return false;
  switch (s.state) {
    case RS_CLEAR:
      return s.reason == RR_NONE && s.result == RE_NONE && s.flags == 0 && s.event_epoch == 0 && s.profile_generation == 0 && s.apply_attempts == 0 &&
             s.verify_mismatches == 0 && s.f4_slots == 0 && s.feature_mask == 0 && s.last_step == 0 && s.fault_code == 0 && s.held_back_mask == 0 &&
             s.latched_ceiling_w == 0 && s.last_step_reg == 0 && s.last_step_readback == 0 && s.mode_at_event == 0 && !committed;
    case RS_PREEMPT_REQUIRED:  // FROM may already be stored at R0 (flag apply_committed) when the live vector was read before the commit; never required
      return s.reason != RR_NONE && s.result == RE_NONE;
    case RS_APPLY_IN_PROGRESS:
      return s.reason != RR_NONE && s.result == RE_NONE && committed;
    case RS_LATCHED_COMPLETE:
      return s.reason != RR_NONE && recovery_result_latched(s.result);
    case RS_BLOCKED:
      return s.reason != RR_NONE && recovery_result_blocked(s.result);
    default:
      return false;
  }
}

constexpr uint8_t recovery_v2_defect(const RecoveryRecordV2 &s) {
  if (s.magic != RECOVERY_V2_MAGIC) return RV2_DEFECT_MAGIC;
  if (s.schema != RECOVERY_V2_SCHEMA) return RV2_DEFECT_SCHEMA;
  if (s.size != RECOVERY_V2_SIZE) return RV2_DEFECT_SIZE;
  if (s.binding != recovery_v2_binding(s)) return RV2_DEFECT_BINDING;
  for (size_t i = 0; i < 3; i++) {
    if (s.reserved0[i] != 0) return RV2_DEFECT_RESERVED;
  }
  for (size_t i = 0; i < 24; i++) {
    if (s.reserved1[i] != 0) return RV2_DEFECT_RESERVED;
  }
  if (s.state > kRecordStateMax || s.reason > kRecoveryReasonMax || s.result > RE_DURABLE_LOST || s.mode_at_event > MODE_FULL ||
      (s.flags & (uint8_t) ~RECOVERY_V2_KNOWN_FLAGS) != 0 || (s.feature_mask & (uint8_t) ~0x1Fu) != 0 || (s.f4_slots & (uint8_t) ~0x3Fu) != 0 ||
      (s.held_back_mask & ~0xFFFFFu) != 0)
    return RV2_DEFECT_CODES;
  if (s.latched_ceiling_w > kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;
  return recovery_v2_invariants_hold(s) ? (uint8_t) RV2_DEFECT_NONE : (uint8_t) RV2_DEFECT_INVARIANT;
}

// The published state of FW-020 from a record (contract 9.2): CLEAR -> NONE; PREEMPT_REQUIRED -> PROTECTING; APPLY_IN_PROGRESS -> RESTORING;
// LATCHED_COMPLETE with PROTECTED_COMPLETE -> PROTECTED, with APPLIED_VERIFIED or ALREADY_AT_PROFILE -> RECOVERED (PREEMPTED_* -> PROTECTED);
// any state with PROTECTED_PARTIAL, PROTECTED_ONLY_BLOCKED_RAISE, BLOCKED_* or DURABLE_LOST -> PROTECTIVE_HOLD. A defective record is PROTECTIVE_HOLD too.
constexpr uint8_t published_state_of(const RecoveryRecordV2 &s) {
  if (recovery_v2_defect(s) != RV2_DEFECT_NONE) return PS_PROTECTIVE_HOLD;
  if (s.result == RE_PROTECTED_PARTIAL || s.result == RE_PROTECTED_ONLY_BLOCKED_RAISE || (s.result >= RE_BLOCKED_LEASE_RESTORE_LOCKED && s.result <= RE_BLOCKED_APPLY_FAILED) ||
      (s.result >= RE_BLOCKED_HEADROOM && s.result <= RE_DURABLE_LOST))
    return PS_PROTECTIVE_HOLD;
  switch (s.state) {
    case RS_CLEAR: return PS_NONE;
    case RS_PREEMPT_REQUIRED: return PS_PROTECTING;
    case RS_APPLY_IN_PROGRESS: return PS_RESTORING;
    case RS_LATCHED_COMPLETE:
      return (s.result == RE_APPLIED_VERIFIED || s.result == RE_ALREADY_AT_PROFILE) ? (uint8_t) PS_RECOVERED : (uint8_t) PS_PROTECTED;
    default: return PS_PROTECTIVE_HOLD;
  }
}

// The latch of FW-021 is "the durable record is not CLEAR", and it fails CLOSED: a record that cannot be read, or is defective, is a latch.
constexpr bool recovery_latch_from(uint8_t load, const RecoveryRecordV2 &s) {
  if (load == RL_ABSENT) return false;  // proven absent: never written, nothing to latch (a fresh dongle)
  if (load != RL_OK) return true;       // unreadable or wrong size: fail closed
  return recovery_v2_defect(s) != RV2_DEFECT_NONE || s.state != RS_CLEAR;
}

}  // namespace ecco_r1
