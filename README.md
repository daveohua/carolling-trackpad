# Carolling Trackpad

**Knock, knock. It’s your laptop. It came carolling.**

Carolling Trackpad turns a Mac’s Force Touch trackpad into a tiny jukebox. It drives the haptic motor to play the melody through the glass, not through the speakers. *Silent Night* and *Jingle Bells* are included and work offline once installed.

## Install and play on a Mac

You’ll need a Force Touch MacBook or a compatible Magic Trackpad, macOS 12 or later. Run the following command in the terminal to run the latest release binary:

```sh
curl -fsSL https://github.com/daveohua/carolling-trackpad/releases/latest/download/play-carols.sh | sh
```

## Build from source

You can also build and run from source by cloning the repo and running the build script:

```sh
git clone https://github.com/daveohua/carolling-trackpad.git
./build.sh
./nospeaker
```

## Credits

The Doorstep Caroller and this fork are by David Ohuabunwa, built on Cody Collier’s [NO SPEAKER](https://github.com/os6/nospeaker). See the [MIT license](LICENSE) and [score credits](carols/SCORES.md).
