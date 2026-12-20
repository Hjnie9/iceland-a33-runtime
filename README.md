# UniXNU desktop components for iceland

This workflow builds the open-source audio HAL, wireless supplicant, BlueTool and QCA capability library for arm64e macOS. Build inputs are pinned to the upstream [UniXNU-sheng](https://github.com/UniXNU/UniXNU-sheng), [Ath12kWifi](https://github.com/UniXNU/Ath12kWifi) and [QcaBluetooth](https://github.com/UniXNU/QcaBluetooth) sources in build.py. The supplicant release is checked against the Ath12kWifi source lock.

The archive contains the compiled modules, their checksums and license notices. System images, Apple executables, device firmware and network settings are outside the scope of this build. Modules require compatible board drivers and a matching OS build. No hardware tests are performed by this workflow.
