use knotrail_zero::foundation::*;
fn stream(game: Game, source: &str, success: bool) -> Panel {
    Panel {
        game,
        source: source.into(),
        rows: (0..4)
            .map(|i| Case {
                id: format!("{source}/{i}"),
                actions: [1, 2],
                features: [i; 15],
                outcomes: std::array::from_fn(|j| {
                    if j % 2 == 0 {
                        0
                    } else if (i < 2) == success {
                        1
                    } else {
                        -1
                    }
                }),
            })
            .collect(),
    }
}

#[test]
fn admission_eligibility_and_authority_are_separate() {
    for game in [Game::ConnectFour, Game::Othello] {
        let folder =
            std::env::temp_dir().join(format!("foundation-{}-{game:?}", std::process::id()));
        std::fs::create_dir(&folder).unwrap();
        for success in [true, false] {
            let path = folder.join(success.to_string());
            let first = begin(
                &path,
                Evidence {
                    discovery: stream(game, "train", true),
                    qualification: stream(game, "private", success),
                },
            )
            .unwrap();
            let receipt = acquire(
                &path,
                Authority {
                    discovery: false,
                    execution: false,
                },
            )
            .unwrap();
            assert_eq!(receipt["accepted"], success);
            let test = stream(game, "assessment", true);
            let original = inspect(&path, Some(&first), &test).unwrap();
            let now = inspect(&path, None, &test).unwrap();
            assert_eq!(original["actions"], now["actions"]);
            let proposed = inspect(&path, receipt["trial"].as_str(), &test).unwrap();
            assert_ne!(original["actions"], proposed["actions"]);
            let enable = change(
                &path,
                0,
                Authority {
                    discovery: true,
                    execution: false,
                },
            );
            assert_eq!(enable.is_ok(), success);
            assert_eq!(restore(&path, game).unwrap().choose([1, 2], &[0; 15]), 1);
            if success {
                change(
                    &path,
                    0,
                    Authority {
                        discovery: true,
                        execution: true,
                    },
                )
                .unwrap();
                assert_eq!(restore(&path, game).unwrap().choose([1, 2], &[0; 15]), 2);
                assert_eq!(inspect(&path, Some(&first), &test).unwrap(), original);
            }
            assert!(inspect(&path, None, &stream(game, "train", true)).is_err());
        }
        std::fs::remove_dir_all(folder).unwrap();
    }
}
