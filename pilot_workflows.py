from pilot_customer import customer_workflow
from pilot_people import contractor_workflow, mentor_workflow


WORKFLOWS = {
    "customer": customer_workflow,
    "contractor": contractor_workflow,
    "mentor": mentor_workflow,
}
