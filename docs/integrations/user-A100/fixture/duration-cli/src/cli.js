import { parseDuration } from "./duration.js";

const input = process.argv[2];

if (!input) {
  console.error("Usage: node src/cli.js <duration>");
  process.exitCode = 1;
} else {
  try {
    console.log(parseDuration(input));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
