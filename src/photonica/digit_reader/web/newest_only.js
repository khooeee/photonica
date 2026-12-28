// Wraps slow work so that only one run happens at a time.
// Calls made meanwhile collapse into one more run at the end.

export function newestOnly(work) {
  let wanted = false;
  let running = null;

  async function keepUp() {
    while (wanted) {
      wanted = false;
      await work();
    }
    running = null;
  }

  return function run() {
    wanted = true;
    running ??= keepUp();
    return running;
  };
}
