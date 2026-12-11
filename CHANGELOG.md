# CHANGELOG

<!-- version list -->

## v1.6.0 (2026-12-11)

### Bug Fixes

- **config**: Reject extra header values with surrounding whitespace
  ([#245](https://github.com/netboxlabs/netbox-mcp-server/pull/245),
  [`c63c5df`](https://github.com/netboxlabs/netbox-mcp-server/commit/c63c5dfc98c70f20d242cac066fb51227fd63fef))

### Chores

- **deps**: Update astral-sh/setup-uv action to v10.4.2
  ([#242](https://github.com/netboxlabs/netbox-mcp-server/pull/242),
  [`d63de10`](https://github.com/netboxlabs/netbox-mcp-server/commit/d63de10f767b9fea97bd9777a1c8814954ab3f8a))

- **deps**: Update python:3.15-alpine3.24 docker digest to 6d811cc
  ([#241](https://github.com/netboxlabs/netbox-mcp-server/pull/241),
  [`6d75dd9`](https://github.com/netboxlabs/netbox-mcp-server/commit/6d75dd9fcbec1c792e28a7ac35615bfaeb7c61e0))

### Features

- **client**: Add NETBOX_EXTRA_HEADERS for NetBox behind a gateway or tunnel
  ([#245](https://github.com/netboxlabs/netbox-mcp-server/pull/245),
  [`c63c5df`](https://github.com/netboxlabs/netbox-mcp-server/commit/c63c5dfc98c70f20d242cac066fb51227fd63fef))


## v1.5.1 (2026-12-07)

### Bug Fixes

- Reject unsupported NetBox URL schemes
  ([#238](https://github.com/netboxlabs/netbox-mcp-server/pull/238),
  [`8752629`](https://github.com/netboxlabs/netbox-mcp-server/commit/87526290ac4e5e5c76bd5c42b17d4c9c4ffb6c63))

- **tools**: Correct changelog examples and response fields
  ([#239](https://github.com/netboxlabs/netbox-mcp-server/pull/239),
  [`d9cf6a9`](https://github.com/netboxlabs/netbox-mcp-server/commit/d9cf6a9edbdd7b52818fb9d2ca4c96f6394a9650))

- **tools**: Keep changelog and available-prefix guidance in tool descriptions
  ([#239](https://github.com/netboxlabs/netbox-mcp-server/pull/239),
  [`d9cf6a9`](https://github.com/netboxlabs/netbox-mcp-server/commit/d9cf6a9edbdd7b52818fb9d2ca4c96f6394a9650))

### Chores

- **deps**: Update ghcr.io/astral-sh/uv docker tag to v0.13.13
  ([#237](https://github.com/netboxlabs/netbox-mcp-server/pull/237),
  [`b44de10`](https://github.com/netboxlabs/netbox-mcp-server/commit/b44de10b04e225852721369474374cd1e7fb5099))

- **deps**: Update non-major github actions
  ([#233](https://github.com/netboxlabs/netbox-mcp-server/pull/233),
  [`111f8ab`](https://github.com/netboxlabs/netbox-mcp-server/commit/111f8ab8136065b0d413477c780690f3b1e2a861))

### Continuous Integration

- Build container images without the layer cache
  ([#236](https://github.com/netboxlabs/netbox-mcp-server/pull/236),
  [`4c6d9bc`](https://github.com/netboxlabs/netbox-mcp-server/commit/4c6d9bca8a72a070eacfaccb596039d08d22613d))

### Testing

- Cover supported and unsupported NetBox URL schemes
  ([#238](https://github.com/netboxlabs/netbox-mcp-server/pull/238),
  [`8752629`](https://github.com/netboxlabs/netbox-mcp-server/commit/87526290ac4e5e5c76bd5c42b17d4c9c4ffb6c63))


## v1.5.0 (2026-12-02)

### Bug Fixes

- **deps**: Update dependency fastmcp to >=4.2.6,<5
  ([#234](https://github.com/netboxlabs/netbox-mcp-server/pull/234),
  [`b28673d`](https://github.com/netboxlabs/netbox-mcp-server/commit/b28673d29118b065dacee50369c2fa16a5f1f6a6))

### Chores

- **renovate**: Give fastmcp its own update group
  ([#230](https://github.com/netboxlabs/netbox-mcp-server/pull/230),
  [`9b6fdbb`](https://github.com/netboxlabs/netbox-mcp-server/commit/9b6fdbba133d63d238856956cedf8ffb947d1e8a))

### Documentation

- Correct the client license reference
  ([#232](https://github.com/netboxlabs/netbox-mcp-server/pull/232),
  [`285460e`](https://github.com/netboxlabs/netbox-mcp-server/commit/285460e119f5438eb34e86d48deef6718d88179b))

- **tools**: Clarify available prefixes docstring
  ([#231](https://github.com/netboxlabs/netbox-mcp-server/pull/231),
  [`8e57fa2`](https://github.com/netboxlabs/netbox-mcp-server/commit/8e57fa2a3adc08c839763523b1ad9b50c6e770bd))

### Features

- **tools**: Add netbox_get_available_prefixes tool
  ([#231](https://github.com/netboxlabs/netbox-mcp-server/pull/231),
  [`8e57fa2`](https://github.com/netboxlabs/netbox-mcp-server/commit/8e57fa2a3adc08c839763523b1ad9b50c6e770bd))


## v1.4.0 (2026-11-23)

### Bug Fixes

- **types**: Resolve ty type errors
  ([#224](https://github.com/netboxlabs/netbox-mcp-server/pull/224),
  [`629d7e0`](https://github.com/netboxlabs/netbox-mcp-server/commit/629d7e06e1f16469f24b79aa39fe067a7ecf03ae))

### Chores

- **deps**: Update actions/checkout action to v7
  ([#226](https://github.com/netboxlabs/netbox-mcp-server/pull/226),
  [`23de29a`](https://github.com/netboxlabs/netbox-mcp-server/commit/23de29a95f4867da329fb1201370ed800167dcf7))

- **deps**: Update astral-sh/setup-uv action to v10
  ([#227](https://github.com/netboxlabs/netbox-mcp-server/pull/227),
  [`6f0de4b`](https://github.com/netboxlabs/netbox-mcp-server/commit/6f0de4bc55394af6b5c433ea1d97a1c263053ca0))

- **deps**: Update non-major github actions
  ([#225](https://github.com/netboxlabs/netbox-mcp-server/pull/225),
  [`da63f24`](https://github.com/netboxlabs/netbox-mcp-server/commit/da63f243cdb3ebd2664ed352b682913bcfd4ff86))

- **dev**: Switch to prek and add ty and typos hooks
  ([#224](https://github.com/netboxlabs/netbox-mcp-server/pull/224),
  [`629d7e0`](https://github.com/netboxlabs/netbox-mcp-server/commit/629d7e06e1f16469f24b79aa39fe067a7ecf03ae))

- **ruff**: Target Python 3.11 to match requires-python
  ([#224](https://github.com/netboxlabs/netbox-mcp-server/pull/224),
  [`629d7e0`](https://github.com/netboxlabs/netbox-mcp-server/commit/629d7e06e1f16469f24b79aa39fe067a7ecf03ae))

### Continuous Integration

- Run ty as a local hook only, not in CI
  ([#224](https://github.com/netboxlabs/netbox-mcp-server/pull/224),
  [`629d7e0`](https://github.com/netboxlabs/netbox-mcp-server/commit/629d7e06e1f16469f24b79aa39fe067a7ecf03ae))

### Features

- **python**: Support Python 3.15 ([#223](https://github.com/netboxlabs/netbox-mcp-server/pull/223),
  [`298b5b8`](https://github.com/netboxlabs/netbox-mcp-server/commit/298b5b86c38be759096713d5dab703a034f65e6f))


## v1.3.1 (2026-11-23)

### Bug Fixes

- **deps**: Update non-major python dependencies
  ([#221](https://github.com/netboxlabs/netbox-mcp-server/pull/221),
  [`86edd13`](https://github.com/netboxlabs/netbox-mcp-server/commit/86edd13aadf7db8cdcfda9d42b738d30b448c915))

### Chores

- **docker**: Use uv image and copy only the venv into runtime stage
  ([#222](https://github.com/netboxlabs/netbox-mcp-server/pull/222),
  [`76c2e2d`](https://github.com/netboxlabs/netbox-mcp-server/commit/76c2e2d50c2a333dcdbd4edfe17b12bf461a70f8))


## v1.3.0 (2026-11-20)

### Bug Fixes

- Bind passthrough sessions to the NetBox user and reject malformed tokens
  ([#198](https://github.com/netboxlabs/netbox-mcp-server/pull/198),
  [`f7807d2`](https://github.com/netboxlabs/netbox-mcp-server/commit/f7807d2ff168eb9179d4a0f42c0976f0005a03f3))

### Chores

- **deps**: Update actions/checkout action to v7
  ([#171](https://github.com/netboxlabs/netbox-mcp-server/pull/171),
  [`780ef0a`](https://github.com/netboxlabs/netbox-mcp-server/commit/780ef0a5d8fdc6283534e9d85619398ceb31f2c4))

- **deps**: Update astral-sh/setup-uv action to v10
  ([#178](https://github.com/netboxlabs/netbox-mcp-server/pull/178),
  [`c258260`](https://github.com/netboxlabs/netbox-mcp-server/commit/c2582604a95e38664ac95518f3b53d00fa7b29c1))

- **deps**: Update non-major github actions
  ([#172](https://github.com/netboxlabs/netbox-mcp-server/pull/172),
  [`5cba404`](https://github.com/netboxlabs/netbox-mcp-server/commit/5cba404608c40142b6a65310810024391ab5f6df))

### Continuous Integration

- Add PyPI publish workflow with Trusted Publisher OIDC
  ([#148](https://github.com/netboxlabs/netbox-mcp-server/pull/148),
  [`79f8044`](https://github.com/netboxlabs/netbox-mcp-server/commit/79f804400f4e79900f0addc6e03335c03e5589dd))

- Dispatch PyPI publish from release-finalize and add package metadata
  ([#148](https://github.com/netboxlabs/netbox-mcp-server/pull/148),
  [`79f8044`](https://github.com/netboxlabs/netbox-mcp-server/commit/79f804400f4e79900f0addc6e03335c03e5589dd))

- Harden PyPI publish and document installing from PyPI
  ([#148](https://github.com/netboxlabs/netbox-mcp-server/pull/148),
  [`79f8044`](https://github.com/netboxlabs/netbox-mcp-server/commit/79f804400f4e79900f0addc6e03335c03e5589dd))

### Features

- Add per-user NetBox token passthrough for the HTTP transport
  ([#198](https://github.com/netboxlabs/netbox-mcp-server/pull/198),
  [`f7807d2`](https://github.com/netboxlabs/netbox-mcp-server/commit/f7807d2ff168eb9179d4a0f42c0976f0005a03f3))

- Per-user NetBox tokens for the HTTP transport (token passthrough)
  ([#198](https://github.com/netboxlabs/netbox-mcp-server/pull/198),
  [`f7807d2`](https://github.com/netboxlabs/netbox-mcp-server/commit/f7807d2ff168eb9179d4a0f42c0976f0005a03f3))

- Publish to PyPI ([#148](https://github.com/netboxlabs/netbox-mcp-server/pull/148),
  [`79f8044`](https://github.com/netboxlabs/netbox-mcp-server/commit/79f804400f4e79900f0addc6e03335c03e5589dd))

### Refactoring

- Drop client IP forwarding, cache TTL setting and testbed
  ([#198](https://github.com/netboxlabs/netbox-mcp-server/pull/198),
  [`f7807d2`](https://github.com/netboxlabs/netbox-mcp-server/commit/f7807d2ff168eb9179d4a0f42c0976f0005a03f3))


## v1.2.3 (2026-11-18)

### Bug Fixes

- Honor capped page sizes during plugin discovery
  ([#195](https://github.com/netboxlabs/netbox-mcp-server/pull/195),
  [`ccbefd3`](https://github.com/netboxlabs/netbox-mcp-server/commit/ccbefd30bec7f07c2e0ceb01ad469543705cb747))

- Normalize discovered plugin paths for NetBox base paths
  ([#190](https://github.com/netboxlabs/netbox-mcp-server/pull/190),
  [`55875d5`](https://github.com/netboxlabs/netbox-mcp-server/commit/55875d526bc60560d7b49609f891a90621b5bf77))

- Preserve relative plugin endpoints under colliding base paths
  ([#190](https://github.com/netboxlabs/netbox-mcp-server/pull/190),
  [`55875d5`](https://github.com/netboxlabs/netbox-mcp-server/commit/55875d526bc60560d7b49609f891a90621b5bf77))

- Validate changelog filters before querying NetBox
  ([#192](https://github.com/netboxlabs/netbox-mcp-server/pull/192),
  [`b5218b0`](https://github.com/netboxlabs/netbox-mcp-server/commit/b5218b008f70e3c9db3b9d30607d7bc56866df62))

- Validate changelog lookup filters before querying NetBox
  ([#192](https://github.com/netboxlabs/netbox-mcp-server/pull/192),
  [`b5218b0`](https://github.com/netboxlabs/netbox-mcp-server/commit/b5218b008f70e3c9db3b9d30607d7bc56866df62))

- **ci**: Dispatch docker-publish after tagging a release
  ([#212](https://github.com/netboxlabs/netbox-mcp-server/pull/212),
  [`8e4716c`](https://github.com/netboxlabs/netbox-mcp-server/commit/8e4716c59667e9cdab80f2682858d6c548568488))

- **client**: Send bulk requests to NetBox list endpoints
  ([#196](https://github.com/netboxlabs/netbox-mcp-server/pull/196),
  [`65fb461`](https://github.com/netboxlabs/netbox-mcp-server/commit/65fb46119510e62ac31f97588f5f9f867963284d))

- **deps**: Batch security updates for 9 Python dependencies
  ([#210](https://github.com/netboxlabs/netbox-mcp-server/pull/210),
  [`6dd379f`](https://github.com/netboxlabs/netbox-mcp-server/commit/6dd379f54764177dedab9fc852224f223f7c8419))

- **http**: Allow CORS requests to terminate MCP sessions
  ([#193](https://github.com/netboxlabs/netbox-mcp-server/pull/193),
  [`6edd97d`](https://github.com/netboxlabs/netbox-mcp-server/commit/6edd97d925c3a3f4980b35499d33b3f963b71714))

- **http**: Allow CORS session termination requests
  ([#193](https://github.com/netboxlabs/netbox-mcp-server/pull/193),
  [`6edd97d`](https://github.com/netboxlabs/netbox-mcp-server/commit/6edd97d925c3a3f4980b35499d33b3f963b71714))

- **renovate**: Drop invalid 'uv' manager from Python group rule
  ([#209](https://github.com/netboxlabs/netbox-mcp-server/pull/209),
  [`2fde0f0`](https://github.com/netboxlabs/netbox-mcp-server/commit/2fde0f08e9c08cc731d305b20dda88c6d376fb59))

- **tools**: Declare readOnlyHint on all tools
  ([#207](https://github.com/netboxlabs/netbox-mcp-server/pull/207),
  [`a9784fc`](https://github.com/netboxlabs/netbox-mcp-server/commit/a9784fcd40f064ab52c7401d52a20ad7409b46d7))

### Chores

- **deps**: Update dependency dnspython to v2.9.2 [security]
  ([#213](https://github.com/netboxlabs/netbox-mcp-server/pull/213),
  [`d93074d`](https://github.com/netboxlabs/netbox-mcp-server/commit/d93074db3aec30490d388f71d0c66ce4cce1e235))

- **deps**: Update dependency opentelemetry-api to v1.45.2 [security]
  ([#214](https://github.com/netboxlabs/netbox-mcp-server/pull/214),
  [`54dc58a`](https://github.com/netboxlabs/netbox-mcp-server/commit/54dc58a8be5a0448a7df1ade6b7d2269df0c7967))

- **deps**: Update dependency virtualenv to v21.14.13 [security]
  ([#211](https://github.com/netboxlabs/netbox-mcp-server/pull/211),
  [`051da83`](https://github.com/netboxlabs/netbox-mcp-server/commit/051da8322fdfc2e91efcb2ea97d414d4fc930693))

### Continuous Integration

- **codeql**: Advanced setup so fork pull requests are analyzed
  ([#216](https://github.com/netboxlabs/netbox-mcp-server/pull/216),
  [`b7d6f20`](https://github.com/netboxlabs/netbox-mcp-server/commit/b7d6f2024fbf25fac6d85d755c509b0498657810))

### Documentation

- Fix pagination in the two-step query example
  ([#197](https://github.com/netboxlabs/netbox-mcp-server/pull/197),
  [`dc8c295`](https://github.com/netboxlabs/netbox-mcp-server/commit/dc8c29575f1af404287ead4e101c642cf7be5d2d))

- List all NetBox MCP tools ([#187](https://github.com/netboxlabs/netbox-mcp-server/pull/187),
  [`e423eb6`](https://github.com/netboxlabs/netbox-mcp-server/commit/e423eb6317c555b35b2486da7fc04d263748a240))

- **claude**: Document the existing test suite and 100-column line length
  ([#188](https://github.com/netboxlabs/netbox-mcp-server/pull/188),
  [`7a5d222`](https://github.com/netboxlabs/netbox-mcp-server/commit/7a5d2220a82c620a304d326d9714435d3703db70))

- **claude**: Tighten wording of test and line-length notes
  ([#188](https://github.com/netboxlabs/netbox-mcp-server/pull/188),
  [`7a5d222`](https://github.com/netboxlabs/netbox-mcp-server/commit/7a5d2220a82c620a304d326d9714435d3703db70))

- **client**: Fix imports and site pagination in the usage guide
  ([#217](https://github.com/netboxlabs/netbox-mcp-server/pull/217),
  [`b9d3cfb`](https://github.com/netboxlabs/netbox-mcp-server/commit/b9d3cfbe99b0044132a71718de2a6942be20fddd))

### Testing

- Exercise changelog filter validation over HTTP
  ([#192](https://github.com/netboxlabs/netbox-mcp-server/pull/192),
  [`b5218b0`](https://github.com/netboxlabs/netbox-mcp-server/commit/b5218b008f70e3c9db3b9d30607d7bc56866df62))

- **http**: Cover browser preflight and session termination
  ([#193](https://github.com/netboxlabs/netbox-mcp-server/pull/193),
  [`6edd97d`](https://github.com/netboxlabs/netbox-mcp-server/commit/6edd97d925c3a3f4980b35499d33b3f963b71714))


## v1.2.2 (2026-10-08)

### Bug Fixes

- **deps**: Upgrade dependencies to resolve security advisories
  ([`c4dcb53`](https://github.com/netboxlabs/netbox-mcp-server/commit/c4dcb538697c68d2922bd711de60484ee025fa29))

- **docker**: Update base image to python 3.14.8 on alpine 3.24
  ([`6383afe`](https://github.com/netboxlabs/netbox-mcp-server/commit/6383afe8ecaac0e9ce87adc3df8309a1288e9524))

### Chores

- **github**: Assign CODEOWNERS to @netboxlabs/eng-ai team
  ([`4715c2b`](https://github.com/netboxlabs/netbox-mcp-server/commit/4715c2be13478ed14a05d42874e6629bb5896074))

- **lint**: Apply ruff 0.16 markdown code block formatting
  ([`9706a6c`](https://github.com/netboxlabs/netbox-mcp-server/commit/9706a6c0280408a86975da566af920c1a5681dcf))

### Continuous Integration

- Retrigger CodeQL analysis
  ([`abbf138`](https://github.com/netboxlabs/netbox-mcp-server/commit/abbf13861908a9c8da0317eb3033e9842a6a0be2))


## v1.2.1 (2026-06-17)

### Bug Fixes

- **deps**: Bump cryptography, pyjwt, python-multipart for security advisories
  ([#161](https://github.com/netboxlabs/netbox-mcp-server/pull/161),
  [`238f423`](https://github.com/netboxlabs/netbox-mcp-server/commit/238f42338977123d9cb90afc9121f9b36b368799))

- **deps**: Update non-major python dependencies
  ([#150](https://github.com/netboxlabs/netbox-mcp-server/pull/150),
  [`8b5fd4b`](https://github.com/netboxlabs/netbox-mcp-server/commit/8b5fd4b05d55b7b13c0eb8f73e9e404faed97971))

- **deps**: Update non-major python dependencies
  ([#135](https://github.com/netboxlabs/netbox-mcp-server/pull/135),
  [`6d4c13b`](https://github.com/netboxlabs/netbox-mcp-server/commit/6d4c13b2decb7311a43a8daeb305d8f15c3b6fcd))

- **transport**: Add optional bearer token authentication for HTTP transport
  ([#162](https://github.com/netboxlabs/netbox-mcp-server/pull/162),
  [`17df465`](https://github.com/netboxlabs/netbox-mcp-server/commit/17df4653ba7be44d3e7b6650e7f9fdf54b860520))

### Chores

- **deps**: Bump gitpython to 3.1.50 and pygments to 2.20.0
  ([`3d08421`](https://github.com/netboxlabs/netbox-mcp-server/commit/3d084213bf5cbcf1bd4259fe4f2c1ef59b49ecad))

- **deps**: Update non-major docker dependencies
  ([#160](https://github.com/netboxlabs/netbox-mcp-server/pull/160),
  [`9a0316f`](https://github.com/netboxlabs/netbox-mcp-server/commit/9a0316f6a3c334413843569f40f1e82bd3aad65c))

- **deps**: Update non-major github actions
  ([#158](https://github.com/netboxlabs/netbox-mcp-server/pull/158),
  [`6658b92`](https://github.com/netboxlabs/netbox-mcp-server/commit/6658b9263b0e48cdd391414f5fc77412bac62f95))

- **deps**: Update sigstore/cosign-installer action to v4
  ([#141](https://github.com/netboxlabs/netbox-mcp-server/pull/141),
  [`1a6bfd6`](https://github.com/netboxlabs/netbox-mcp-server/commit/1a6bfd688c66b28ab54746c776b3e8ff3a1c4cfc))

- **renovate**: Add top-level minimumReleaseAge for full coverage
  ([#156](https://github.com/netboxlabs/netbox-mcp-server/pull/156),
  [`a06a2e4`](https://github.com/netboxlabs/netbox-mcp-server/commit/a06a2e49e8d65131fe883e7e60ebd35eef691d24))

- **renovate**: Extend the central org preset
  ([#157](https://github.com/netboxlabs/netbox-mcp-server/pull/157),
  [`9638a48`](https://github.com/netboxlabs/netbox-mcp-server/commit/9638a487c22db555e65c706dc8f4f127b0c9cf07))

- **renovate**: Raise stability window to 7-day org standard
  ([#154](https://github.com/netboxlabs/netbox-mcp-server/pull/154),
  [`3adb98c`](https://github.com/netboxlabs/netbox-mcp-server/commit/3adb98cc65fd9b7cabb2a686010906a60f6b16b8))

### Documentation

- Add Community section and remove em dashes
  ([#149](https://github.com/netboxlabs/netbox-mcp-server/pull/149),
  [`6c97e7e`](https://github.com/netboxlabs/netbox-mcp-server/commit/6c97e7e779d56a75931a17c915a6aeff24f9fa92))


## v1.2.0 (2026-05-26)

### Bug Fixes

- Reject __in lookups, suggest list-as-value form
  ([#144](https://github.com/netboxlabs/netbox-mcp-server/pull/144),
  [`7900563`](https://github.com/netboxlabs/netbox-mcp-server/commit/79005630ebf718c4c922212d7dfa9dcd940a920a))

- **ci**: Extract full release notes from CHANGELOG
  ([#118](https://github.com/netboxlabs/netbox-mcp-server/pull/118),
  [`d5b3657`](https://github.com/netboxlabs/netbox-mcp-server/commit/d5b365760153487fd342387e749948765a98153b))

- **ci**: Regenerate uv.lock in release PR workflow
  ([#118](https://github.com/netboxlabs/netbox-mcp-server/pull/118),
  [`d5b3657`](https://github.com/netboxlabs/netbox-mcp-server/commit/d5b365760153487fd342387e749948765a98153b))

- **deps**: Update non-major python dependencies
  ([`2bd86b2`](https://github.com/netboxlabs/netbox-mcp-server/commit/2bd86b2a8d04867ed7c1dda51e57f2f6c3fea6eb))

- **filters**: Reject relationship id list lookups
  ([#144](https://github.com/netboxlabs/netbox-mcp-server/pull/144),
  [`7900563`](https://github.com/netboxlabs/netbox-mcp-server/commit/79005630ebf718c4c922212d7dfa9dcd940a920a))

### Chores

- Regenerate uv.lock for v1.1.0 version bump
  ([#118](https://github.com/netboxlabs/netbox-mcp-server/pull/118),
  [`d5b3657`](https://github.com/netboxlabs/netbox-mcp-server/commit/d5b365760153487fd342387e749948765a98153b))

- **ci**: Sign and attest published images, pin base by digest
  ([#134](https://github.com/netboxlabs/netbox-mcp-server/pull/134),
  [`17f4866`](https://github.com/netboxlabs/netbox-mcp-server/commit/17f48661230c14706418cd9e8b160f6252f4e6c6))

- **deps**: Bump the uv group across 1 directory with 2 updates
  ([#146](https://github.com/netboxlabs/netbox-mcp-server/pull/146),
  [`c7838cc`](https://github.com/netboxlabs/netbox-mcp-server/commit/c7838ccccb43312d77b8be78ba9284be37c0309c))

- **deps**: Bump the uv group across 1 directory with 5 updates
  ([#133](https://github.com/netboxlabs/netbox-mcp-server/pull/133),
  [`613395c`](https://github.com/netboxlabs/netbox-mcp-server/commit/613395cc509183feb97541ecceddacc3b9f4f87d))

- **deps**: Bump urllib3 in the uv group across 1 directory
  ([#140](https://github.com/netboxlabs/netbox-mcp-server/pull/140),
  [`c1912eb`](https://github.com/netboxlabs/netbox-mcp-server/commit/c1912ebbf9bec5c94f23d53d57d2e14218b1a043))

- **deps**: Update actions/attest-build-provenance action to v4
  ([#139](https://github.com/netboxlabs/netbox-mcp-server/pull/139),
  [`335cad8`](https://github.com/netboxlabs/netbox-mcp-server/commit/335cad855a35494789f27d092990c196ef85e189))

- **deps**: Update actions/github-script action to v9
  ([#111](https://github.com/netboxlabs/netbox-mcp-server/pull/111),
  [`a65bbca`](https://github.com/netboxlabs/netbox-mcp-server/commit/a65bbca2508a72df332520c7ab79d1fe3c5d23bc))

- **deps**: Update dependency pytest to v9.0.3 [security]
  ([`efb955d`](https://github.com/netboxlabs/netbox-mcp-server/commit/efb955d53cbcf449a9855dceca0077efa0ca1bdd))

- **deps**: Update github/codeql-action action to v4.35.3
  ([`5d728c6`](https://github.com/netboxlabs/netbox-mcp-server/commit/5d728c625d6532805b3ea16d54e330b7e26baec3))

- **deps**: Update non-major github actions
  ([#138](https://github.com/netboxlabs/netbox-mcp-server/pull/138),
  [`8f80b9d`](https://github.com/netboxlabs/netbox-mcp-server/commit/8f80b9dd2f2fda4d977cbbb209cbbc818fc833b5))

- **deps**: Update python:3.14-alpine3.23 docker digest to 5a824eb
  ([#142](https://github.com/netboxlabs/netbox-mcp-server/pull/142),
  [`8f8c25c`](https://github.com/netboxlabs/netbox-mcp-server/commit/8f8c25c8e6f12e2c2e827a5d9cc51b77e5aae918))

### Continuous Integration

- Publish images to Docker Hub instead of GHCR
  ([`ea7b264`](https://github.com/netboxlabs/netbox-mcp-server/commit/ea7b26439c124c746257863c3cfb4e7198bab733))

- Skip floating tags for pre-release versions
  ([`6a86784`](https://github.com/netboxlabs/netbox-mcp-server/commit/6a86784c85a0c114c1c5dad591c5990c07bccb19))

### Documentation

- Add CONTRIBUTING.md and clarify project scope
  ([#128](https://github.com/netboxlabs/netbox-mcp-server/pull/128),
  [`d22280b`](https://github.com/netboxlabs/netbox-mcp-server/commit/d22280b5bd16121cbd583d96bc89a59c25570eec))

- Clarify NetBox lookup filter support
  ([#144](https://github.com/netboxlabs/netbox-mcp-server/pull/144),
  [`7900563`](https://github.com/netboxlabs/netbox-mcp-server/commit/79005630ebf718c4c922212d7dfa9dcd940a920a))

### Features

- Add CORS_ORIGINS setting ([#137](https://github.com/netboxlabs/netbox-mcp-server/pull/137),
  [`1df7f4d`](https://github.com/netboxlabs/netbox-mcp-server/commit/1df7f4df82aac0b5271cc7c4c34e69b10c40c992))


## v1.1.0 (2026-04-20)

### Bug Fixes

- Exclude requires-python from Renovate bumps
  ([`e7c7c44`](https://github.com/netboxlabs/netbox-mcp-server/commit/e7c7c4468fd2ee5507bb91e5087d564a06a663bd))

- Gracefully handle fork PR comment permissions
  ([`1c38983`](https://github.com/netboxlabs/netbox-mcp-server/commit/1c38983f0135f84aa50b839992d0b94d59dbdff9))

- Handle bearer authentication for v2 tokens
  ([`4a80e22`](https://github.com/netboxlabs/netbox-mcp-server/commit/4a80e22d0f1f418574369f57d8ebf84bbd0c51ce))

- Handle edge cases in filter parsing for n8n compatibility
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- Improve n8n MCP ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- Improve n8n MCP client compatibility with JSON Schema types
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- Lower minimum supported Python version to 3.11
  ([#66](https://github.com/netboxlabs/netbox-mcp-server/pull/66),
  [`9120b22`](https://github.com/netboxlabs/netbox-mcp-server/commit/9120b22f4dc71787eb8108f1fcaa873dc8c761e7))

- Restore Dockerfile and lockfile from main
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- Scope requires-python exclusion to pep621 manager only
  ([`e1f0ff5`](https://github.com/netboxlabs/netbox-mcp-server/commit/e1f0ff5c0a4797f8f3f3e67eb8ca6885b99cdbfc))

- Upgrade vulnerable dependencies and Alpine packages
  ([`9d908b0`](https://github.com/netboxlabs/netbox-mcp-server/commit/9d908b0aa0ed7d5b10d0380f38b1bab6d1fe2a17))

- Use string types for n8n MCP client compatibility
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- **ci**: Add CHANGELOG insertion flag for python-semantic-release v10
  ([#116](https://github.com/netboxlabs/netbox-mcp-server/pull/116),
  [`6543edf`](https://github.com/netboxlabs/netbox-mcp-server/commit/6543edff6f9219f51e9ca005a2d5f81fdd9eb0e9))

- **ci**: Pin GitHub Actions to commit SHAs for security
  ([#67](https://github.com/netboxlabs/netbox-mcp-server/pull/67),
  [`8ce4429`](https://github.com/netboxlabs/netbox-mcp-server/commit/8ce442919ebb9aec374aa8e4e8f54cc5c04a0f39))

- **deps**: Update dependency fastmcp to >=3.2.0,<4
  ([`3178086`](https://github.com/netboxlabs/netbox-mcp-server/commit/317808694cec726883d33693e99270d57ef546ea))

- **deps**: Update non-major python dependencies
  ([`aba4862`](https://github.com/netboxlabs/netbox-mcp-server/commit/aba486257fd3b91d34c2138fae151b06ec431054))

- **docker**: Use Python 3.13 for pre-built wheel availability
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

- **tests**: Update for FastMCP 3.x API (remove .fn from tool calls)
  ([`9331910`](https://github.com/netboxlabs/netbox-mcp-server/commit/93319102f5e2789397d7c4a4e85d1b4dc9ad5715))

### Chores

- Add ruff as linter ([#65](https://github.com/netboxlabs/netbox-mcp-server/pull/65),
  [`56ff780`](https://github.com/netboxlabs/netbox-mcp-server/commit/56ff7807ccc8e2379663f002da70d4157361888f))

- Add ruff as linter ([#62](https://github.com/netboxlabs/netbox-mcp-server/pull/62),
  [`b1d1fe1`](https://github.com/netboxlabs/netbox-mcp-server/commit/b1d1fe1873e17feb398805b636b22696d63d0648))

- Added in full set of linting and applied lints
  ([#65](https://github.com/netboxlabs/netbox-mcp-server/pull/65),
  [`56ff780`](https://github.com/netboxlabs/netbox-mcp-server/commit/56ff7807ccc8e2379663f002da70d4157361888f))

- Moved ruff to dev and added pre-commit hook
  ([#65](https://github.com/netboxlabs/netbox-mcp-server/pull/65),
  [`56ff780`](https://github.com/netboxlabs/netbox-mcp-server/commit/56ff7807ccc8e2379663f002da70d4157361888f))

- Run ruff on repo ([#65](https://github.com/netboxlabs/netbox-mcp-server/pull/65),
  [`56ff780`](https://github.com/netboxlabs/netbox-mcp-server/commit/56ff7807ccc8e2379663f002da70d4157361888f))

- Set rangeStrategy to bump in Renovate config
  ([`7ab23dd`](https://github.com/netboxlabs/netbox-mcp-server/commit/7ab23dd3de1ce234e82bff4e3aa2635f3b6171d4))

- **ci**: Add Ruff and Python matrix in workflow
  ([#66](https://github.com/netboxlabs/netbox-mcp-server/pull/66),
  [`9120b22`](https://github.com/netboxlabs/netbox-mcp-server/commit/9120b22f4dc71787eb8108f1fcaa873dc8c761e7))

- **deps**: Bump cryptography in the uv group across 1 directory
  ([#110](https://github.com/netboxlabs/netbox-mcp-server/pull/110),
  [`a740f5a`](https://github.com/netboxlabs/netbox-mcp-server/commit/a740f5a6600f43d8db3a32fc6bae251abe3b1563))

- **deps**: Bump fastmcp to 2.14.x to address security concerns
  ([#60](https://github.com/netboxlabs/netbox-mcp-server/pull/60),
  [`bb32fe3`](https://github.com/netboxlabs/netbox-mcp-server/commit/bb32fe3f3e51b5c422bba7d8eb47b5a71336043a))

- **deps**: Bump filelock in the uv group across 1 directory
  ([#71](https://github.com/netboxlabs/netbox-mcp-server/pull/71),
  [`14ec2fe`](https://github.com/netboxlabs/netbox-mcp-server/commit/14ec2fe7fb7d1f998eb2bfc50aaa67382447cdd5))

- **deps**: Bump python-multipart in the uv group across 1 directory
  ([#70](https://github.com/netboxlabs/netbox-mcp-server/pull/70),
  [`9137450`](https://github.com/netboxlabs/netbox-mcp-server/commit/91374504f352f593028d97ba5c697dc68b8e478a))

- **deps**: Bump virtualenv in the uv group across 1 directory
  ([#68](https://github.com/netboxlabs/netbox-mcp-server/pull/68),
  [`9df2ced`](https://github.com/netboxlabs/netbox-mcp-server/commit/9df2ced11b13b9b100f5ad568cfcabce36d5e602))

- **deps**: Pin GitHub Actions digests in Renovate config
  ([`7920fe7`](https://github.com/netboxlabs/netbox-mcp-server/commit/7920fe7e563fb2b300ff53a6ceb45280e090b0d8))

- **deps**: Remove ruff dependency from main project deps and lock files
  ([`a128ddd`](https://github.com/netboxlabs/netbox-mcp-server/commit/a128ddd5a83c46bef0b79a3172dcc57950bfadb0))

- **deps**: Update actions/checkout action to v6
  ([`8e1088a`](https://github.com/netboxlabs/netbox-mcp-server/commit/8e1088a4be97bd0695b6836eddf4189a3246dc16))

- **deps**: Update actions/setup-python action to v6
  ([`0bc4c1a`](https://github.com/netboxlabs/netbox-mcp-server/commit/0bc4c1a1248274ed01fc004f6aa89018179898e8))

- **deps**: Update astral-sh/setup-uv action to v8
  ([`965ab93`](https://github.com/netboxlabs/netbox-mcp-server/commit/965ab93fad257c4058a895a0c628b2d464ba0ec0))

- **deps**: Update dependencies and Python support
  ([#63](https://github.com/netboxlabs/netbox-mcp-server/pull/63),
  [`92a923a`](https://github.com/netboxlabs/netbox-mcp-server/commit/92a923a3727bfd61c808f605addce979a8b9533a))

- **deps**: Update dependency fastmcp to v3.2.0 [security]
  ([`f165558`](https://github.com/netboxlabs/netbox-mcp-server/commit/f1655580980140370cd241c0565618e294f55601))

- **deps**: Update dependency pytest to v9.0.3 [security]
  ([#113](https://github.com/netboxlabs/netbox-mcp-server/pull/113),
  [`48bb7a6`](https://github.com/netboxlabs/netbox-mcp-server/commit/48bb7a6e2382679f05d774d20c97682c9981e240))

- **deps**: Update docker/build-push-action action to v7
  ([`c4cd483`](https://github.com/netboxlabs/netbox-mcp-server/commit/c4cd48319b1a39776b9661664284505d5c773c04))

- **deps**: Update docker/login-action action to v4
  ([`c975c32`](https://github.com/netboxlabs/netbox-mcp-server/commit/c975c324c54c981a0ef98b3e5e57ea9dd35603b0))

- **deps**: Update docker/metadata-action action to v6
  ([`f2208db`](https://github.com/netboxlabs/netbox-mcp-server/commit/f2208dbf856990171f4777f71868f74f6daae465))

- **deps**: Update docker/setup-buildx-action action to v4
  ([`be31cc8`](https://github.com/netboxlabs/netbox-mcp-server/commit/be31cc8ceeb418cfea863b3a55aa75a3d88cdfd6))

- **deps**: Update docker/setup-qemu-action action to v4
  ([`628dd4a`](https://github.com/netboxlabs/netbox-mcp-server/commit/628dd4aec141fe2727ca20e045a594c350d6227f))

- **deps**: Update multiple Python dependencies
  ([`1c20ac6`](https://github.com/netboxlabs/netbox-mcp-server/commit/1c20ac60722312e13b7a4c45ca557238d9e7116a))

- **deps**: Update non-major github actions
  ([#109](https://github.com/netboxlabs/netbox-mcp-server/pull/109),
  [`480795f`](https://github.com/netboxlabs/netbox-mcp-server/commit/480795fc89a3d8b2edebff69a9a5999cd20ecd3c))

- **deps**: Update non-major github actions
  ([`d40d861`](https://github.com/netboxlabs/netbox-mcp-server/commit/d40d86102a4de56f38b0d8ab00c4824923b3a666))

- **deps**: Update ruff-pre-commit to v0.15.2
  ([`308f9a0`](https://github.com/netboxlabs/netbox-mcp-server/commit/308f9a0ab8cbddf6f7cf633aeb58f9d246e562ed))

- **deps**: Upgrade FastMCP 3
  ([`ece2bef`](https://github.com/netboxlabs/netbox-mcp-server/commit/ece2bef0565cd300d07e1873160b86193c5593c6))

- **docker**: Update Python base image and enhance metadata
  ([#64](https://github.com/netboxlabs/netbox-mcp-server/pull/64),
  [`a29f43b`](https://github.com/netboxlabs/netbox-mcp-server/commit/a29f43b335b7504009fe6b75d9ccc96db59e1748))

### Continuous Integration

- Add workflow for multi-arch Docker build and publish
  ([#64](https://github.com/netboxlabs/netbox-mcp-server/pull/64),
  [`a29f43b`](https://github.com/netboxlabs/netbox-mcp-server/commit/a29f43b335b7504009fe6b75d9ccc96db59e1748))

- Simplify release workflows ([#114](https://github.com/netboxlabs/netbox-mcp-server/pull/114),
  [`f805f72`](https://github.com/netboxlabs/netbox-mcp-server/commit/f805f72f3ab5296053d56b266d39b60467339e71))

- Switch release workflow to PR-based flow
  ([#114](https://github.com/netboxlabs/netbox-mcp-server/pull/114),
  [`f805f72`](https://github.com/netboxlabs/netbox-mcp-server/commit/f805f72f3ab5296053d56b266d39b60467339e71))

### Documentation

- **server**: Explain n8n float-type workaround and add MCP-boundary tests
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

### Features

- Add container scanning and daily rescan workflows
  ([`478a52f`](https://github.com/netboxlabs/netbox-mcp-server/commit/478a52f5d372bc7c1ee6a4b50c6823436d713b21))

- Add NetBox v4.2-v4.5+ compatibility
  ([#69](https://github.com/netboxlabs/netbox-mcp-server/pull/69),
  [`c2538cc`](https://github.com/netboxlabs/netbox-mcp-server/commit/c2538cc9579a76e31a5fd87a472194207fbcdea4))

- Add Source column to vulnerability scan tables
  ([`7f51672`](https://github.com/netboxlabs/netbox-mcp-server/commit/7f516724ce1d96d262dca55000f85dc120ec7fa2))

### Refactoring

- Remove requests dependency and migrate to httpx
  ([`895a477`](https://github.com/netboxlabs/netbox-mcp-server/commit/895a47707a1bcacc41341e966a68db3c078eaf31))

- Simplify parameter parsing with shared helper and add tests
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))

### Testing

- Add comprehensive tests for endpoint fallback mechanism
  ([#69](https://github.com/netboxlabs/netbox-mcp-server/pull/69),
  [`c2538cc`](https://github.com/netboxlabs/netbox-mcp-server/commit/c2538cc9579a76e31a5fd87a472194207fbcdea4))

- Update ordering tests for simplified string-only parameter
  ([#61](https://github.com/netboxlabs/netbox-mcp-server/pull/61),
  [`d6f4c12`](https://github.com/netboxlabs/netbox-mcp-server/commit/d6f4c12aa111a1f36cc5dfd718e100f6439d6b58))


## v1.0.0 (2025-10-31)

### 🚨 BREAKING CHANGES

**Simpler installation and execution.** The server now uses a standard Python package layout with a dedicated command. You'll need to update your configuration:

- **Command change**: `uv run server.py` → `uv run netbox-mcp-server`
- **Claude Desktop/Code**: Update `args` to use `netbox-mcp-server` instead of `server.py`
- **Docker**: Rebuild images (CMD updated to use new entry point)

See [README.md](README.md) for updated configuration examples.

### What's New

#### Enhanced Search & Querying

- **Global search across object types**: New `netbox_search_objects` tool lets you search for devices, sites, IP addresses, and more in a single query
- **Selective field filtering**: Reduce token usage by requesting only the fields you need (e.g., just `name` and `status` instead of complete objects)
- **Smarter pagination**: Control result set sizes with `limit` and `offset` parameters, plus automatic `count`, `next`, and `previous` metadata for navigating large datasets
- **Custom result ordering**: Sort results by any field with the `ordering` parameter (e.g., `-name` for reverse alphabetical, or `['site', '-id']` for multi-field sorting)
- **Better error messages**: Input validation now catches unsupported filter patterns before they reach the NetBox API

#### Easier Deployment & Configuration

- **Simple command**: Run with `netbox-mcp-server` instead of `python server.py`
- **Docker support**: Official Dockerfile for containerized deployments
- **Flexible configuration**: Pass settings via environment variables or command-line arguments
- **Configurable logging**: Set `LOG_LEVEL` environment variable to control verbosity (default: INFO)

#### Security & Reliability

- **Security update**: Upgraded to FastMCP 2.13 to address security vulnerability
- **Production-ready**: Comprehensive CI/CD pipeline with automated testing against live NetBox instances

---

## v0.1.0 (2025-10-14)

- Initial Release
