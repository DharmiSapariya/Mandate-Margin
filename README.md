<!-- kya-gateway-idea: publish-v1 -->
# KYA Gateway-IIT-B

**How should a bank decide whether an AI assistant can pay this particular bill?**

Team **Mandate Lab** · Perfios × Techfest, IIT Bombay · Problem 2, *Know Your Agent*

![An editorial print of two neighboring homes, each with its own electricity meter, connected to the same utility pole.](assets/metered-homes.png)

A customer has two electricity accounts. Both November bills are **₹1,850**. Both go to the same electricity company. The customer opens their bank and authorizes payment for **service A**, up to **₹2,500**. An assistant presents a genuine signed grant. Looking at its login, the payee and the amount still leaves one important question unanswered. **Which service did the customer actually approve?**

[Try the four cases](#try-four-payment-decisions) · [Follow the bank’s checks](#how-the-bank-decides) · [Explore the research question](#who-earned-the-last-confirmation) · [See what would count as a win](#what-would-convince-us)

**Reading offline?** Open [the interactive edition](idea.html) from the extracted folder. It includes a keyboard-accessible case picker and revealable answers. On GitHub, open any of the four cases below.

## Try four payment decisions

In each case, Cedar proposes to pay **₹1,850 for service A**. Cedar has a valid grant covering that service. Decide whether the bank should allow, ask the customer, wait for evidence, or block. Then expand the case. These are illustrations of the proposed policy.

<details>
<summary><strong>1. Cedar paid last month’s bill after the customer reviewed it. This month’s records match.</strong></summary>

**ALLOW.** Last month the customer reviewed the exact terms on the bank’s private screen. The bank can link that confirmation to a settled bill for Cedar, this service and the same active grant. The new bill is current, ordinary transaction risk is low and capacity remains.

The bank can issue a short-lived approval for this month’s exact terms. The posting service checks them again before it writes one ledger entry. Last month’s receipt cannot itself pay a new bill.

</details>

<details>
<summary><strong>2. The household paid last month, but Lumen was the assistant that earned the confirmation.</strong></summary>

**STEP-UP.** The household and electricity company are familiar. Cedar is also legitimately enrolled. The previous customer-reviewed payment belongs to Lumen. Under the proposed policy, the customer sees **service A, Electric Co, November, ₹1,850, INR and the bill reference** on the bank’s own screen.

A fresh confirmation can approve this attempt. A decline or timeout produces no payment. Whether that extra prompt helps enough to justify asking is the question we want to test.

</details>

<details>
<summary><strong>3. The bank cannot retrieve the current bill from its registry.</strong></summary>

**HOLD.** The bank has an instruction and a grant, but it cannot establish whether this bill is current, already paid or superseded. It records what is missing and checks again when the source becomes available. The screen shows a pending review. The ledger receives no new entry.

</details>

<details>
<summary><strong>4. The bank’s active customer instruction now names service B. Cedar still proposes A.</strong></summary>

**BLOCK.** The amount, payee, presenter and grant can all match the earlier case. The active instruction names the other service. The reason shown to a reviewer is *“The customer approved service B. This proposal names service A.”* There is no new payment and no grant use is consumed.

</details>

## How the bank decides

![Three independently checked records: a signed grant covers Cedar and the service, a customer instruction identifies the authorized service, and the bank registry identifies the payable bill. All must support the same proposed payment.](assets/authorization.svg)

| What the bank asks | Evidence it can use | Why it matters |
|---|---|---|
| Who acted? | An authenticated presenter plus a session estimate of human, scripted bot or LLM agent | A familiar-looking interaction may still be uncertain. Key possession and a behavioral guess have different meanings. |
| What may this assistant do? | A signed, scoped grant with an amount cap, expiry, permitted payee and remaining uses | An authenticated assistant still has limited authority. |
| What did the customer ask for? | An active, independently recorded instruction on the customer’s bank screen | The assistant cannot supply the only copy of the instruction used to check its own proposal. |
| What is payable now? | One current bank-side bill for the service, period, payee, amount and currency | A repeated or superseded bill can look identical on the assistant’s screen. |
| What happened? | A receipt written together with approval use, budget use and bill closure | A repeated identical request should return the original receipt and create no second entry. |

For one ordered banking session the proposed scoring API returns an **actor class**, an **Agent Trust Score from 0 to 100** (higher means stronger support for letting this action proceed), an **action**, **ranked reasons** and **latency**. It also shows when the actor estimate is uncertain. A high score cannot override a revoked grant or a mismatched service.

## Who earned the last confirmation?

![In October the customer independently confirmed Cedar’s payment for service A. In November a new bill is proposed. A prior receipt earned by Cedar can support Cedar’s next review decision under the proposed rule. It cannot transfer to Lumen.](assets/confirmation-history.svg)

The bank can already remember a customer and a familiar biller. We want to find out whether it matters **which authenticated assistant** completed the earlier payment after the customer checked its exact terms.

The comparison uses two explicitly enrolled assistants, each with its own grant against the same household service allowance. Either assistant’s payment consumes the same budget. A qualifying receipt links a completed prior bill to the customer’s exact review, the named assistant and its key, the same service, grant and instruction version. Changing the agent, grant or instruction ends that continuity. An automatic payment cannot earn a customer-confirmed receipt.

<details>
<summary><strong>Where this idea can fail</strong></summary>

Suppose Cedar, the grant, the invoice, the past receipt and the entire observed session are identical in two cases. In one, the customer quietly changed their mind. The bank sees the same inputs and must make the same decision. A fresh question can uncover that preference. Familiarity alone cannot.

If an ordinary rule using previous settlements works just as well, the experiment should say so. Signed mandates and exact payment confirmation already have substantial prior art.

</details>

## What would convince us?

Give each policy the same starting bank state, current bill, customer instruction and posting safeguards. Compare fresh confirmation on every eligible bill, ordinary customer–biller history, previous settlement by the same assistant, and the proposed customer-confirmed history. Include an ordinary rule with exactly the same information as KYA. It should make the same decisions.

| Proposed success condition | Evidence needed |
|---|---|
| Reduce legitimate prompt burden | The lower one-sided 95% confidence bound is at least **10 fewer prompts per 100 eligible legitimate bills** versus always asking. |
| Limit extra adverse completions | The upper one-sided 95% bound is at most **one additional adverse completion per 100 eligible adverse proposals** versus always asking. |
| Show the value of the agent-specific detail | Improve on ordinary customer–biller history at comparable prompt burden. Test whether prior settlement by the same assistant already explains the benefit. |

The proposal also calls for at least **1,000 labeled sessions**, including **50 genuine, consented human sessions**, plus a held-out agent framework or configuration. Report classification and abstention, adverse ranking, false blocks, customer friction, cost and laptop scoring latency. Count real participants, generated traces and policy replays separately.

<details>
<summary><strong>Why we are asking this question</strong></summary>

In an earlier local experiment, the selective policy requested **4** confirmations and posted **2 of 4** adverse cases. Always asking requested **7** and posted **1 of 4**. Both used the same protected writer across 12 designed cases. The ledger writes were observed. The adverse labels and customer replies were stipulated. The team has collected **zero genuine human sessions** so far. The proposed use of presenter-specific confirmation history has no measured result yet.

</details>

## What informed the idea

Google’s AP2 specification already describes signed checkout and payment mandates. Visa describes how a relying party can verify an agent’s signed request. RBI’s bill-payment directions provide a domestic reference for fetching a bill before payment. KYA’s research question concerns the value of the extra receipt information once those basic controls are present. [AP2 specification](https://github.com/google-agentic-commerce/AP2/blob/v0.2.0/docs/ap2/specification.md) · [Visa Trusted Agent Protocol](https://developer.visa.com/docs/trusted-agent-protocol/trusted-agent-protocol-specifications) · [RBI BBPS Directions](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12616)

<details>
<summary><strong>Publish this idea pack to GitHub</strong></summary>

With Git installed and GitHub CLI signed in to github.com, run this from the extracted folder.

~~~sh
bash publish.sh
~~~

The helper creates or updates your private **KYA-Gateway** repository with this README, the offline edition, the companion illustrations and the helper. It uses a temporary Git checkout and a normal push. An existing unrelated or public repository with that name is left alone. [GitHub CLI documentation](https://cli.github.com/manual/gh_repo_create)

</details>

The cover illustrates fictional homes. [Illustration credit and prompt](assets/artwork.txt)
