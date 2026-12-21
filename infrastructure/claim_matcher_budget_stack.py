from typing import Any

from constructs import Construct
import aws_cdk as cdk
from aws_cdk import aws_budgets as budgets


class ClaimMatcherBudgetStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        email = cdk.CfnParameter(
            self,
            "BudgetAlertEmail",
            type="String",
            description="Email address for monthly AWS cost budget alerts.",
            min_length=3,
            allowed_pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
            constraint_description="Enter a valid email address.",
        )

        subscriber = {
            "subscriptionType": "EMAIL",
            "address": email.value_as_string,
        }

        budgets.CfnBudget(
            self,
            "MonthlySpendLimit",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_name="claim-matcher-monthly-usd-5",
                budget_limit=budgets.CfnBudget.SpendProperty(amount=5, unit="USD"),
                time_unit="MONTHLY",
                budget_type="COST",
            ),
            notifications_with_subscribers=[
                {
                    "notification": {
                        "notificationType": "ACTUAL",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 80,
                        "thresholdType": "PERCENTAGE",
                    },
                    "subscribers": [subscriber],
                },
                {
                    "notification": {
                        "notificationType": "ACTUAL",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 100,
                        "thresholdType": "PERCENTAGE",
                    },
                    "subscribers": [subscriber],
                },
                {
                    "notification": {
                        "notificationType": "FORECASTED",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 80,
                        "thresholdType": "PERCENTAGE",
                    },
                    "subscribers": [subscriber],
                },
            ],
        )
