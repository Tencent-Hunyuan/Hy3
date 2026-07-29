# Duration CLI integration fixture

This is a deliberately small repository used to verify Hy3 inside different AI coding tools.

## Current behavior

```powershell
node src/cli.js 15m
# 900
```

Single-component durations work, but composite durations fail:

```powershell
node src/cli.js 1h30m
# Invalid duration: 1h30m
```

## Exercise

Update `parseDuration` so it:

1. supports `1h30m`, `2m10s`, and `1h2m3s`;
2. keeps support for single-component values;
3. allows whitespace only around the whole value;
4. rejects gaps, missing units, repeated units, and units in the wrong order;
5. passes `npm test`;
6. does not add runtime dependencies.

## Commands

```powershell
npm test
node src/cli.js 1h30m
```

The fixture contains no private code, API Key, account information, or user document.
