# Codeclip PR videos

Connect a repository from [Codeclip team settings](https://trycodeclip.com/account?tab=team). Codeclip opens a setup pull request containing the workflow and its permissions. Once merged, a same-repository PR that is ready for review gets one clip link in its conversation. That link shows progress until the video is ready.

Each job downloads the latest stable Linux x64 CLI from the official Codeclip release channel, verifies the GitHub release asset digest and binary version, and records the version in the job summary. A missing or invalid release fails before reserving a video. The workflow pins the Action independently of the CLI version.

GitHub OIDC authorizes each job for its own PR. Repository analysis uses GitHub Actions compute. Video generation uses the connected Codeclip workspace allowance and sharing settings.
