# Controls

Configure buttons in **Settings > Set up controllers…**. The launcher writes
`controls.ini`; [troubleshooting](TROUBLESHOOTING.md#controllers-and-keyboard) describes pad
detection and the available input backends.

## Controller vibration

**Settings > Controls > Controller vibration** offers **Auto**, **Off**, **Weak**
and **Normal**. The default is **Auto**, including when upgrading an older
settings file. Auto follows the game: European Online vibrates at Normal strength;
the US version and European 01.00 stay off because they make no actuator calls.
This preserves Xbox vibration already available to European Online players in
1.2.5. The setting is saved and applies the next time the game starts.
**Xbox controllers only:** the game sends vibration to every XInput slot assigned to the player, even if the driver reports no motors.
Keyboard, direct HID and DirectInput devices have no vibration output. In
particular, DualShock and DualSense pads read directly never receive output
reports, including through DirectInput, so their Bluetooth mode stays unchanged.

The US Online program (`NPUB30009` v01.00) has no vibration calls. With Weak or
Normal chosen explicitly, its host effect
reads the fight at live frame boundaries: a light pulse for damage taken, a
stronger one for a counter, launch or heavy hit, a longer one for a KO, and a
very light pulse when blocking. In offline Versus each player feels only their
own hits; online only the local player's pad responds. Replay playback and
spectating have no vibration. The effect never writes game memory or runs for
rollback re-simulation.

The European Online program (`NPEA00019` v02.0x) imports
`cellPadGetCapabilityInfo` and `cellPadSetActDirect`. Its own actuator requests
are used instead of the US effect. Actuator 0 controls the small motor (on/off)
and actuator 1 the large motor (0–255). Weak reduces motor strength; Normal uses
the normal level. The US strengths and durations are original rounded
approximations informed by a local capture of EU native requests. The motors
stop after requests expire, when input is paused,
when a pad is removed, when the window closes, on normal exit, and with Off.
Output is sent by the pad worker only when the motor values change.
Off creates no vibration worker or event and makes no XInput output calls.
Guest controller capabilities stay identical regardless of the connected hardware.

After identifying the installed game, the launcher resolves Auto and passes
`PS3_CONTROLLER_VIBRATION=0`, `weak` or `normal`; its explicit
choice takes priority over an inherited variable or an Extra settings line.
For direct runs the same variable selects the level; unset uses Auto by game version.
No real controller test was possible on the development machine. Automated
checks use a fake motor sink, so actual strength, timing and device compatibility
still need a hardware check.
