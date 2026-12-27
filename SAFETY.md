# Safety

ECCO-Pro is **experimental software that can write settings to a battery inverter**. This document explains what it can change, what that can mean in practice, what protections exist, and, just as important, what it cannot protect you from. Please read it before connecting ECCO to real equipment.

ECCO-Pro is provided **without warranty** and is not a certified product. See [No warranty](#no-warranty).

## 1. What ECCO can write

The firmware can write only a small, fixed set of inverter registers. An automated test pins the set, so widening it requires a visible code change and review.

| Registers | What they control | Features that write them |
|---|---|---|
| 22-24 | Inverter real-time clock | Clock (RTC) correction |
| 230, 232 | Grid-charge current and grid-charge enable | Free Power |
| 244 | Load/export mode (allow export, essentials, zero export) | Export-mode policy, Dump-to-Grid containment |
| 250-261 | Time-of-use slot times and power limits | Manual TOU, Free Power, Dump-to-Grid |
| 268-279 | Time-of-use slot target SOC, charge source and mode | Manual TOU, Free Power |

Everything else is **read-only**, including the export-limit register (245), battery protection thresholds, grid-protection settings and anything related to the inverter's safety trips. ECCO does not write installer-level protection settings.

There is **no automatic optimiser** that decides, on its own, to change these. Writes happen when you start an action, or when a schedule that **you configured and armed** starts one. A scheduled action runs unattended once armed, so treat arming a schedule as a decision to let ECCO write while you are not watching.

> **In preparation, not installed, off by default.** The repository now holds an offline build of an *optional* standing permission for **Free Power** only: you would give it, with two taps, for a limited time and inside limits you choose; ECCO could then book one dated run at a time through the same schedule, only while every check reads good, and it can never give, renew or widen the permission itself (a Home Assistant restart suspends it until you resume it, and one tap switches it off and ends an automatic run that ECCO can prove it started: ECCO presses End and Restore Now as soon as the dongle confirms the run, keeps trying every minute until it has, and tells you if that takes more than 5 minutes; it can press only while the dongle's status reads ACTIVE - VERIFIED OK: after a refused second press of the start button in the same run the status reads REJECTED for the rest of the run, ECCO then presses nothing, and only the dongle's own protections or your End stop that run; the dongle's own timer and restore are not changed). This also holds for a tap, a hold or a lost setting in the seconds while a run is still starting, even if the dongle's readings are late: ECCO keeps its start attempt open until it has proof that nothing started. A Home Assistant restart in the middle of a start is different: an Off is kept across a restart (the run is ended once, provided the time of the start button can be read again afterwards: see the plain cost below), but a hold or a lost setting that came before the restart is not, so set it again or tap Off. Two different things are kept apart here. First, the dongle's own protective stops: its timer, its dead-man switch (a safety stop that works by itself when contact is lost), its import ceiling guard, its independent safety stop and your own End Free Power - Restore Now button. They act on any run, whoever started it, they need no proof of who started it, and nothing described here changes them. Your End button, like STOP GRID CHARGING, reaches the dongle only through Home Assistant: while Home Assistant is down you cannot press either, and only the inverter's own screen (main screen, gear icon, SYSTEM MODE, System2 tab, the Grid boxes of the timer rows) helps then. They are not all the same kind of stop: your own End button and the dongle's timer put the settings saved before the run back (the dongle can hold such a restore back, or lock it until you decide, when its own checks say so); the dead-man switch, the import ceiling guard and the independent safety stop stop the charging and, in the default protect-only mode, leave your settings as they are until you restore them (they clear the Grid boxes of every ticked slot, also your night charge slot's, and those boxes stay unticked until you act). The dongle holds its own import ceiling (11,000 W, or the lower supply limit stored on it in amps) and does not read the ceiling value in Home Assistant. These stops have corner cases that are on the firmware review's list and are not changed here: a restore that the dongle holds back or locks, and one code path (finding C3-GAP, read in the firmware, not yet run on a test bench) that can leave the import ceiling guard silent in a Free Power run that is started within 10 minutes of the last raise after an earlier import breach. Before you start a Free Power run, check that no import breach has stopped charging in the last 10 minutes. Second, the automatic ending by ECCO in Home Assistant, which has five reasons only (the permission is off or suspended, a hold is set, a setting the run needs is lost, the price is no longer free, or the end time does not match the booking): ECCO ends a run for those five reasons only when it can prove that it started that run; for any run it cannot prove it presses nothing, keeps looking and tells you. The reason that a setting the run needs is lost (the saved profile is no longer valid, or the house import ceiling in Home Assistant is 0 or unreadable) is a routine soft reason of ECCO in Home Assistant, not an emergency stop: if that value is lost, the dongle's own import ceiling guard keeps working, and a ceiling that you set lower than the dongle's in Home Assistant is enforced only by ECCO in Home Assistant, which is soft. The plain cost: if the time of the start button for ECCO's own run can never be read (for example because Home Assistant restarted in the middle of an automatic start), ECCO will not end that run by itself for those five reasons; the dongle's own timer still ends it at its end time, its other protective stops above act on their own causes, and you can press End Free Power - Restore Now yourself (through Home Assistant). The same cost applies when the start script's own result says that ECCO's own press never reached the dongle or that it did not confirm that it started the run, or that the dongle gave no answer to it (a late start of that very press looks the same), and when the start script could not write its press identity: ECCO then leaves the run alone and tells you. Some cases stay open on purpose: if you press the start button yourself in the few seconds after ECCO's own start attempt has finished and before the dongle reports a run, ECCO takes it for your own run and does not end it for you; a press that carries a user id is never taken for ECCO's (a person who presses the dongle's start button on the dashboard, or starts ECCO's own start script himself, carries his user id, so ECCO leaves that run alone, which is the safe direction; this is proven on an isolated test Home Assistant only, and one real press on a supervised day is still owed); and any other press of the dongle's raw start button, whether it comes before, during or after ECCO's own press, is recognised because it does not carry the context id of ECCO's own start script run (the start script writes that id into a helper right before each press, and ECCO compares it with the press at the moment the press is made): such a press, with or without a user id, is written down at once, nothing in that booking is taken for ECCO's, ECCO presses no End for it and tells you (a press by another automation of your house is the example: an earlier build took it for ECCO's own press when ECCO's own press had been refused, dropped or lost, and ended that run). One booking is one run: once the dongle's lease flag has read off after ECCO's own run (a normal end, a stop that does not put your settings back such as the dead-man switch or the independent safety stop, a lost link, or a Home Assistant restart during which the run ended), no later run belongs to that booking, so ECCO presses no End for a later start, whether you make it yourself with your user id or something else does: a press it sees while the booking is still open is written down and you are told, as for any foreign press (once ECCO's verdict has closed the booking, which happens within about a minute of a stop that does not put your settings back, ECCO touches nothing in that booking and the verdict message is what you get), and a second press while ECCO's own run is still going on is refused by the dongle and is not counted as a foreign start. What stays open, said plainly (shown in the simulator and on an isolated test Home Assistant only; nothing of it is proven on the real dongle or the real button): a press that Home Assistant did not see made as a state change of the start button (it reached the dongle by another route, or Home Assistant was restarting or busy) can be taken for ECCO's own press during the whole time from the start of ECCO's start script until the script ends, which includes its wait for the dongle's answer (up to about two minutes) and, after a refused attempt, its retries (up to ten minutes): the start script's own result then decides, and that result can itself be wrong (it writes STARTED OK for somebody else's run when its own press was refused or dropped and Free Power turned active while it waited). In that case ECCO may end that run for one of its five reasons (its End press asks the dongle to put your settings back, which the dongle can hold back as said above; a press made after the schedule was switched off is never taken for ECCO's); and a Home Assistant restart in the middle of a start does not end the run by itself (a later Off, hold or lost setting does). If you tap Off while a run is going on, or may be starting, that ECCO has not yet proved is its own, the answer says CHECKING, never ENDING and never the plain OK, and names End Free Power - Restore Now; for a run that began with a press that was not ECCO's own start script's, a run that began although its booking was cancelled, a run after ECCO's own run for the booking had ended, and when the write of ECCO's press identity failed so that ECCO's own press looks foreign, it also says that ECCO will not end it (also when ECCO had taken the run for its own and the start script's own result then says that its press did not start it: ECCO then leaves the run alone, and the answer says so): ECCO looks again at every minute tick and ends that run only if it proves that it started it (within a minute once the run has begun), and otherwise will not end it and tells you in a notice about a minute after the run began; use End Free Power - Restore Now to end it yourself. This covers your own run after an automatic start of ECCO failed: ECCO writes down the moment you press the start button yourself (a press that was not its own start script's, recognised because it does not carry the context id of ECCO's own start script run), so it does not take that run for its own, not even after a Home Assistant restart before your press, or a short loss of the dongle link after it, that makes the time of the start button unreadable (an unreadable time is no proof). A run that ECCO cannot prove is its own, while ECCO's booking for it is still open, is never left alone silently: about a minute after it began you get a notice, which says either that ECCO leaves the run alone (it has seen that the press was not its own) or that ECCO cannot prove yet that it started the run, looks again every minute and ends it only if it can then prove it and a reason to stop exists; either way you can end the run yourself with End Free Power - Restore Now, and either way the dongle's own timer, dead-man switch and import ceiling guard still protect that run, whoever started it. A start button whose time cannot be read never proves who pressed it: ECCO then leaves the run unmarked, looks again every minute and tells you (the plain cost above). ECCO also counts a run as its own only if the dongle's run began after the press of the start button, not before it, and, when Home Assistant did not see ECCO's own press being made, only if the stored press still carries ECCO's own context id, the press was made at or after the booked start and the start script's own result says that it pressed (a start under way, STARTED OK or a start transaction that began; never blocked, refused, cancelled or empty, and not an outcome it could not confirm): an owner's own run that began before the booked start, even if ECCO's start script then makes a refused press, is left alone. One check was open before this could ever be switched on: the checks were repeated about once a minute and not at the very moment a run starts, so a change in the last seconds before a start could only be answered by ending the run afterwards. In the offline build the Free Power start script now also reads the permission and the checks at the very moment of each press of an automatic booking (a booking you armed yourself is not affected), and it writes the context id of its own run into one new helper right before each press, which is how ECCO recognises its own press; the changed script and the guard must be installed together, the changed script is not installed, and installing it is a separate decision of yours. Automatic **Dump to Grid** is parked and cannot be given. Until the owner has proved the function, accepted the rule text and installed it, the paragraph above stays exactly true, and nothing in this note changes what ECCO does today.

## 2. What the writes can do in practice

These are consequences of the settings, not hypothetical software faults:

| Change | Possible effect |
|---|---|
| Grid charging on (Free Power) | The inverter imports from the grid to charge the battery, at the power you set, up to the limits of the system. Import can be expensive outside a cheap-rate window, and a high charge power can approach your supply or breaker limits |
| Battery discharge ceilings and slot SOC targets (TOU, Dump-to-Grid) | The battery can discharge faster, slower or to a different level than your usual setup. It can reach low SOC sooner, leaving less energy for the evening or for backup. Dump-to-Grid never commands more than its build-time command ceiling: 3000 W by default, configurable up to 8000 W. Only 3000 W is hardware tested; see [docs/dev/dump-to-grid-ceiling.md](docs/dev/dump-to-grid-ceiling.md) for what to check before raising it |
| Export / load mode (244) and Dump-to-Grid | The system can export energy to the grid, or stop exporting. Export may be restricted by your connection agreement or tariff (see [Grid operator requirements](#6-grid-operator-and-regulatory-requirements)) |
| Clock correction (22-24) | A wrong inverter clock moves time-of-use slots. A correct clock correction normally helps, but a bad write can shift when charging and discharging happen |
| Anything left half-applied | If an action is interrupted, the inverter can be left with temporary settings until they are restored, by ECCO after recovery, or by you |

ECCO cannot know your tariff, your connection agreement, your installer's limits, or your battery manufacturer's recommended operating range. **You** are responsible for choosing values that suit them.

## 3. Back up the inverter configuration first

Before connecting ECCO to a real inverter:

1. Record **every** inverter setting you can see, using the inverter's own display and/or the manufacturer's own app or the installer's tools (screenshots with your account details cropped out are fine). Keep a dated copy somewhere safe.
2. Pay particular attention to: time-of-use table, grid-charge settings, battery SOC limits and shutdown/low-battery settings, work mode, export/zero-export setting and any installer-set power or export limit.
3. Keep the installer's contact details and the manufacturer's recovery instructions to hand.

ECCO's **fallback profile** saves a user-captured subset of settings in the controller and can show whether the live inverter still matches it. It is **not** a full backup, and ECCO cannot currently apply it for you unless you start the owner action RESTORE_PROFILE of the firmware build in this repository (a dongle that runs an older build cannot apply it at all), and only recovery mode FULL does it by itself after a dead-man stop, step by step through the import gate; the default recovery mode, protect only, does not (see [Restore and fallback behaviour](#8-restore-and-fallback-behaviour)). Your own record is the backup.

## 4. Unsupported models and firmware

- Only the systems in [SUPPORTED_HARDWARE.md](SUPPORTED_HARDWARE.md) have any evidence of working, and at present that evidence covers a single reference system. **No model is listed as supported yet.**
- Register layouts and meanings can differ between models, phases, battery types and **firmware versions**, including within one brand. A register that is a charge current on one model may mean something else on another.
- The firmware targets a single-phase, low-voltage register layout. Three-phase, high-voltage-battery and other layouts are **unsupported**.
- Inverter firmware updates can change behaviour. After an inverter update, re-verify ECCO read-only before allowing writes.
- **If your system is not listed:** run read-only first (leave every write-enable switch off), compare ECCO's displayed values against the inverter's own display, and do not enable writes. A compatibility report is welcome (see [SUPPORT.md](SUPPORT.md)). Register meanings are not independently documented by a vendor reference in this repository.

## 5. Electrical work and installation

- ECCO is software and a low-voltage controller. It does not change your wiring, but the controller connects to the inverter's communications port. Follow the inverter manufacturer's instructions and have a **suitably qualified person** do any work inside or on the inverter, the battery or the mains side.
- Use an RS485 adapter appropriate for the port. The firmware has no direction-control line, so an automatic-direction adapter is needed.
- Never open an enclosure or touch live parts based on anything in this project.
- Do not use ECCO to bypass an installer-set limit, a battery manufacturer's limit, or a protection setting.

## 6. Grid operator and regulatory requirements

- Grid-connected generation and storage are usually subject to local rules and to your connection agreement. In the UK, for example, an export-capable system may need to be notified to or approved by the distribution network operator (DNO) under the applicable engineering recommendation, may have an agreed export limit, and your tariff or export scheme may have its own conditions. Other countries have equivalent rules.
- Features that **allow or increase export** (export mode, Dump-to-Grid) can take you outside those conditions. ECCO does not know your agreed limit and does not read it from your DNO. Dump-to-Grid can export up to its configured command ceiling plus any PV, so a higher configured ceiling means more export.
- Check with your installer, your DNO/grid operator and your energy supplier **before** enabling any export-related or grid-charging feature, and keep ECCO's power settings within what you are permitted to do.
- Responsibility for compliance rests with the system owner.

## 7. Other Modbus masters and manufacturer cloud apps

- The ECCO controller assumes it is the **only Modbus master** on the RS485 port it uses. Do not connect another logger, gateway or controller to the same bus while ECCO is writing. Two masters can collide, corrupt each other's reads and writes, and produce results neither expects.
- Never run two ECCO controllers with the same identity on one bus or network. The ESP32-S3 variant replaces the classic controller; it does not run beside it.
- The manufacturer's own app, cloud service or logger may also change inverter settings, either directly or through its own communications path. If something else changes a setting while an ECCO action is active:
  - ECCO's restore may overwrite that change or may refuse to proceed (it tries to detect "neither the original nor the intended state" and then stops and waits for a person);
  - register 244 changes during a Free Power action are detected and block automatic restore until a person decides;
  - the safety and fallback views show a mismatch (drift), but **ECCO cannot stop other tools from changing the inverter**.
- When using ECCO, avoid changing the same settings from another tool at the same time.

## 8. Restore and fallback behaviour

**What exists today**

| Behaviour | Status |
|---|---|
| **Snapshot before write.** Free Power, register 244 and Dump-to-Grid take a snapshot of the original values and store it durably in the controller *before* writing | Hardware tested on the reference system |
| **Verify after write.** Writes are read back and compared exactly. A mismatch is a failure, not a success | Hardware tested |
| **Timers and watchdog in the controller.** Free Power and Dump-to-Grid are time-limited. The controller ends and restores them itself, so Home Assistant being unavailable does not stop the restore. If the bus is busy it retries. One case differs in the firmware build of this repository: if Home Assistant is lost for 300 seconds before the timer ends, the dead-man switch stops grid charging and closes the lease without putting the saved settings back (they come back when you restore the saved profile, or by itself in recovery mode FULL) | Hardware tested for the normal paths |
| **Durable records survive reboots.** After a reboot the controller reads its records. An unreadable record is treated as *unknown*, not *clear*, and blocks writes | Hardware tested for the register 244 durable transaction recovery; every other path Offline only. In the firmware build of this repository, after a reboot with a lease open the dongle also stops grid charging at once and holds in recovery; it does not resume the run |
| **Bounded retries, then a person decides.** Repeated restore failures or an unrecognised inverter state lock further automatic writes and ask for an operator decision | Offline only |
| **Operator recovery** (review live state, force restore original, accept current state) | **Offline only.** Not hardware tested |
| **Fallback profile**: save, invalidate and compare a user-captured profile | Hardware tested |
| **Applying the fallback profile / automatic failback if Home Assistant is lost** | **Off by default.** If Home Assistant is lost, ECCO does **not** put the inverter back to a saved profile in the default recovery mode (protect only). The firmware build in this repository can write the saved profile back when you start RESTORE_PROFILE, and, only in recovery mode FULL, by itself after a dead-man stop; that is offline-tested only and not installed on every dongle |

**What this means for you**

- A temporary action still ends on its timer without Home Assistant (if Home Assistant is lost for 300 seconds first, the dead-man switch of the firmware build in this repository ends it earlier by stopping grid charging and holding in recovery). A *manual* TOU apply has **no** automatic rollback; you own it.
- If the controller **loses power, crashes or loses the RS485 link during an active action**, the inverter keeps whatever settings were last written until they are restored, by ECCO after it recovers or by you. Do not assume the inverter has returned to its original state until you have checked it.
- **Firmware upgrades:** flash new firmware only when no durable recovery obligation is open (all recovery markers read *clear*). A different firmware version may not understand an older version's stored record and will treat it as a blocked obligation.
- After a controller is replaced, its stored state does **not** migrate. Re-save the fallback profile and re-enter its stored settings (see the developer docs for the S3 swap).
- Restoring a good state is a **test you should run yourself**: before relying on any feature, do a short, low-power run while watching the inverter and confirm it returns to your recorded settings.

## 9. Battery reserve

What is enforced today, and by which layer:

- **Intelligence (advisory only)** plans against an *effective reserve*: the larger of your **user reserve** (configurable,
  default 40%), a **technical minimum** and, optionally, a reserve value read from Home Assistant at run time (an input only).
  Recommended targets keep a further safety margin (default 5 percentage points) above it; it never recommends a target
  below that floor, and it cannot write to the inverter. Intelligence does **not** read the inverter's own battery
  shutdown setting. The technical minimum defaults to 10% as a placeholder: **set
  it to the minimum permitted by your inverter / battery configuration**. 10% is not a universal battery-safety minimum.
- **Dump-to-Grid** stops at a stop level you choose. The firmware refuses a stop level below 10% and the Home Assistant scripts
  bound it to 10-90% (default 25%). These are software bounds of this feature, **not** a statement of what is safe for your
  battery. The dongle's firmware does **not** read your reserve: it enforces only the stop level it was given. The Home Assistant
  start routes do read it. The scheduled Dump to Grid and the guarded Start Dump to Grid script use the *effective reserve*
  (`sensor.ecco_plan_effective_reserve`: the larger of your reserve and a running Prepare for power cut reserve). The scheduled
  start raises the stop level it stages to at least that reserve (rounded up, never lowered) and reads the reserve again just
  before it presses Start; the guarded start refuses when the stop level on the dongle is below the reserve. Both refuse to start
  when the reserve cannot be read or is not a number from 0 to 100. The Dump lease guard (a separate package, when you install
  it) ends a running Dump if the reserve rises above the stop level the Dump latched. Limits, stated plainly: this covers ECCO's own
  starts only, not the dongle's own Start button (release gate RG-ST3) and not an administrator; the guard is software in Home
  Assistant and does nothing while Home Assistant is down; and after a Dump ends, the house keeps using the battery, so the
  reserve is a limit on what ECCO sells, not a floor the battery can never fall below.
- Home Assistant also has a reserve helper, `input_number.ecco_minimum_reserve_soc` (0-80%; you can change it at any time in
  Home Assistant, and Home Assistant keeps your value across restarts and updates; a one-time defaults automation in the core
  package sets it to a starting value of 40% when Home Assistant first starts with ECCO and never runs again, so 40% is a
  starting value, not a limit). No firmware feature uses it. The Home Assistant start scripts of the scheduled and guarded Dump to Grid use it, through the effective reserve described above, as a floor for the stop level they stage. Intelligence can take it as a run-time input, and then it can only **raise** the effective reserve, never lower it.
- The inverter's own battery protection settings (for example its shutdown / low-battery levels) remain the final protection.
  ECCO does not change them.
- Set the Dump-to-Grid stop level at or above your configured reserve and at or above the minimum your inverter / battery
  configuration permits.

## 10. Reporting a safety problem

If ECCO wrote something unexpected, restored incorrectly, or left your inverter in a changed state:

1. Turn all ECCO write-enable switches off and, if necessary, disconnect the controller from the RS485 bus.
2. Restore your inverter settings from your own record.
3. Report it privately if it could affect others or is a security issue ([SECURITY.md](SECURITY.md)), otherwise through a bug report ([SUPPORT.md](SUPPORT.md)). Describe what happened without secrets, serial numbers, account ids, addresses or household telemetry.

## No warranty

ECCO-Pro is provided "as is", **without warranty of any kind**, express or implied, including fitness for a particular purpose. To the extent the law allows, the authors and contributors are **not liable** for any loss or damage arising from its use, including loss of energy, financial loss, equipment damage, voided manufacturer warranties or consequences under a grid connection agreement. The project's licence (GPL-3.0-or-later) contains the legally operative "Disclaimer of Warranty" (section 15) and "Limitation of Liability" (section 16); this section is a plain-language summary and does not replace them. See [LICENSE](LICENSE).
