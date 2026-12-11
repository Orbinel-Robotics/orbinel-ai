# orbinel-ai

AI for **Kheiron**, the 6-axis desktop robot arm by Orbinel Robotics: computer vision, voice commands and data collection for robot learning.

> Status: **early stage.** The folders below are the starting structure; most of the code is still to be written.

| Folder | What goes there | Status |
|---|---|---|
| `vision/` | Camera input, object detection, pose estimation, "pick the red cube" | empty |
| `voice/` | Speech recognition and spoken commands mapped to robot actions | empty |
| `lerobot/` | Kheiron plugin for [LeRobot](https://github.com/huggingface/lerobot) (teleoperation, datasets, policies) | draft, never run on hardware |

Related projects: [kheiron](https://github.com/Orbinel-Robotics/kheiron) (the robot: hardware and firmware) and [orbinel-software](https://github.com/Orbinel-Robotics/orbinel-software) (Motion simulator, Studio editor).

## Rules for this repository
- **Python 3.12+.** One `pyproject.toml` per package.
- **No model weights or datasets in git.** Put them on the Hugging Face Hub and link them here.
- **Check the license of every model and dataset you use** and write it in the folder README. Prefer permissive licenses (MIT, Apache-2.0, BSD); flag "non-commercial" ones clearly.
- **Safety first:** code that moves the real robot must respect joint limits and must never bypass the hardware emergency stop.

## Contributing
Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## License
Code: [MIT](LICENSE). Models and datasets keep their own licenses, listed in each folder.

The names **Orbinel**, **Kheiron** and the Orbinel logo are not covered by the MIT license: you may use and modify the code, but not the names or the logo to present your work as ours.

---

**In italiano:** IA per Kheiron (visione, comandi vocali, raccolta dati per LeRobot). Progetto open source con licenza MIT; i nomi Orbinel e Kheiron e il logo restano di Orbinel. Per contribuire leggi CONTRIBUTING.md.
