// Static hosting only: the course and its zip are plain files, there is no server logic.
export default {
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },
};
