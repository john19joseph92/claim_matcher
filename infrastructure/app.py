#!/usr/bin/env python3
import os

import aws_cdk as cdk

from claim_matcher_budget_stack import ClaimMatcherBudgetStack
from claim_matcher_stack import ClaimMatcherStack

app = cdk.App()
account = os.environ.get("CDK_DEFAULT_ACCOUNT")

ClaimMatcherStack(
    app,
    "ClaimMatcherStack",
    env=cdk.Environment(account=account, region="ap-southeast-2"),
)

ClaimMatcherBudgetStack(
    app,
    "ClaimMatcherBudgetStack",
    env=cdk.Environment(account=account, region="ap-southeast-2"),
)

app.synth()
