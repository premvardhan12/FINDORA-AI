import { readFileSync } from "node:fs";
import {
  initializeTestEnvironment,
  assertSucceeds,
  assertFails,
} from "@firebase/rules-unit-testing";
import {
  doc,
  getDoc,
  setDoc,
  updateDoc,
  deleteDoc,
} from "firebase/firestore";

const rules = readFileSync(new URL("../firestore.rules", import.meta.url), "utf8");

const env = await initializeTestEnvironment({
  projectId: "demo-campusbot",
  firestore: {
    host: "127.0.0.1",
    port: 8080,
    rules,
  },
});

try {
  await env.clearFirestore();

  await env.withSecurityRulesDisabled(async (context) => {
    const firestore = context.firestore();
    await setDoc(doc(firestore, "lost_items/l1"), {
      reporter_id: "alice",
    });
    await setDoc(doc(firestore, "found_items/f1"), {
      reporter_id: "alice",
    });
    await setDoc(doc(firestore, "matches/m1"), {
      lost_reporter_id: "alice",
      found_reporter_id: "bob",
    });
    await setDoc(doc(firestore, "recovery_requests/r1"), {
      claimant_id: "alice",
      finder_id: "bob",
    });
    await setDoc(doc(firestore, "notifications/n1"), {
      user_id: "alice",
      read: false,
    });
  });

  const alice = env.authenticatedContext("alice").firestore();
  const bob = env.authenticatedContext("bob").firestore();
  const anon = env.unauthenticatedContext().firestore();

  await assertSucceeds(getDoc(doc(alice, "lost_items/l1")));
  await assertFails(getDoc(doc(bob, "lost_items/l1")));
  await assertFails(setDoc(doc(alice, "lost_items/new"), {
    reporter_id: "alice",
  }));

  await assertSucceeds(getDoc(doc(alice, "found_items/f1")));
  await assertFails(getDoc(doc(bob, "found_items/f1")));
  await assertFails(setDoc(doc(alice, "found_items/new"), {
    reporter_id: "alice",
  }));

  await assertSucceeds(getDoc(doc(alice, "matches/m1")));
  await assertSucceeds(getDoc(doc(bob, "matches/m1")));
  await assertFails(getDoc(doc(anon, "matches/m1")));

  await assertSucceeds(getDoc(doc(alice, "recovery_requests/r1")));
  await assertSucceeds(getDoc(doc(bob, "recovery_requests/r1")));

  await assertSucceeds(getDoc(doc(alice, "notifications/n1")));
  await assertFails(getDoc(doc(bob, "notifications/n1")));
  await assertSucceeds(
    updateDoc(doc(alice, "notifications/n1"), { read: true })
  );
  await assertFails(deleteDoc(doc(alice, "notifications/n1")));

  await assertSucceeds(
    setDoc(doc(alice, "users/alice"), { name: "Alice" })
  );
  await assertFails(getDoc(doc(bob, "users/alice")));

  console.log("PASS: All Firestore security rules checks passed.");
} finally {
  await env.cleanup();
}
