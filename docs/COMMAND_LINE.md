# RustDeskV from a command line

`tools/cli/rustdeskv.py` sets RustDeskV up and pairs your own devices from a terminal. It needs Python 3 and RustDeskV
itself. It works on a Linux computer (with or without a screen) and in Termux on an Android phone.

## Install

Phone (Termux):

```sh
pkg install python curl
curl -fsSL https://raw.githubusercontent.com/Victorious93/rustdeskV/master/tools/cli/rustdeskv.py -o "$PREFIX/bin/rustdeskv"
chmod +x "$PREFIX/bin/rustdeskv"
termux-fix-shebang "$PREFIX/bin/rustdeskv"
```

Linux computer:

```sh
sudo curl -fsSL https://raw.githubusercontent.com/Victorious93/rustdeskV/master/tools/cli/rustdeskv.py -o /usr/local/bin/rustdeskv
sudo chmod +x /usr/local/bin/rustdeskv
```

## What a command line can and cannot do

| | Linux computer | Android phone (Termux) |
|---|---|---|
| Pair, list and remove devices | yes | yes |
| Open a session with a paired device | opens the RustDeskV window (needs a screen) | opens the RustDeskV app |
| Use your own server | yes (`sudo`) | remembered for codes only; enter it in the app |
| Set the password | yes (`sudo`) | in the app |
| Let others control this device | `sudo rustdeskv host on` | in the app: Android asks for screen capture and, for control, Accessibility |
| Limit control to paired devices | yes (`sudo rustdeskv pair`) | in the app: Settings > ID whitelisting |

RustDeskV has no text-only viewer. A computer without a screen can be connected **to** (a paired device can open
RustDesk's Terminal on it), but cannot view other screens.

## Pair two devices

Both must use the same server (see [the private server kit](../deploy/private-server/README.md)).

On the computer:

```sh
sudo rustdeskv server set 100.64.0.10 YOUR_SERVER_PUBLIC_KEY
sudo rustdeskv host on
sudo rustdeskv password
sudo rustdeskv code --name pc        # prints a code starting RDV1.
```

On the phone (the ID is on the app's main screen):

```sh
rustdeskv id set 123456789
rustdeskv server set 100.64.0.10 YOUR_SERVER_PUBLIC_KEY
rustdeskv pair RDV1.code-from-the-computer
rustdeskv code --name phone
```

Back on the computer:

```sh
sudo rustdeskv pair RDV1.code-from-the-phone
```

Then `rustdeskv connect pc` on the phone opens the session in the app.

## What pairing means

- The code holds a name, a RustDeskV ID and your server's address and public key. It holds **no password**.
- `pair` asks you to confirm in a terminal, so a script or an AI agent cannot pair for you.
- On a computer, pairing puts the ID on RustDeskV's ID whitelist. It applies to every session type.
- The password still decides who gets in. A device reports its own ID, so the list narrows who may try; it is not proof
  of identity.
- `sudo rustdeskv unpair phone` removes the ID. Removing the last one leaves the computer closed to every ID;
  `sudo rustdeskv lock off` reopens it to anyone with the password.
- An open session stays open until you close it. If you stop trusting a device, change the password too.

## VictorLinux

On VictorLinux the same commands are part of `victor-rustdeskv` (`sudo victor-rustdeskv pair CODE`, `code`, `list`,
`unpair`, `lock off`, `connect`) in images built after VictorLinux added them. Nothing to install. Turn the server and
host on there with `victor-rustdeskv server on` and `victor-rustdeskv setup`.

## Tested

Unit tests with a simulated RustDeskV and Android (`python3 -m unittest` in `tools/cli`). **Not** run against a real
RustDeskV install, a phone or two devices.
