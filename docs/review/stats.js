import http from "k6/http";
import { check } from "k6";

export const options = {
  vus: 4,
  duration: "20s",
  thresholds: { checks: ["rate==1"], http_req_failed: ["rate==0"] },
};

export default function () {
  const res = http.get("http://127.0.0.1:18082/review/" + __ENV.COURSE + "/stats", {
    headers: { Authorization: "Bearer " + __ENV.REVIEW_BEARER },
    redirects: 0,
  });
  check(res, {
    "correct private history": r => r.status === 200 &&
      r.json("count") === Number(__ENV.EXPECTED_COUNT) &&
      r.json("correct") === 5 && r.json("results").length === 3 && r.json("wrong").length === 0,
  });
}
