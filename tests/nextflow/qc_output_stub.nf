// Exercise only the stub output contract. The historical control uses its old interface.
include { integronfinderResourceRecord } from '../../lib/integronfinder_runtime'
include { INTEGRONFINDER; INTEGRONFINDER_RESOURCE_PROBE } from '../../modules/nf-core/integronfinder'

workflow QC_OUTPUT_STUB {
    take:
    records

    main:
    if (!workflow.stubRun) error 'This output contract requires -stub-run'
    def helper = file("${moduleDir}/../../bin/integronfinder_runtime_resources.py", checkIfExists: true)
    def topology = file("${moduleDir}/../../bin/integronfinder_topology.py", checkIfExists: true)
    INTEGRONFINDER_RESOURCE_PROBE(records, helper, topology)
    identity = INTEGRONFINDER_RESOURCE_PROBE.out.identity.map { meta, receipt ->
        integronfinderResourceRecord(meta, receipt)
    }
    INTEGRONFINDER(records.join(identity, failOnDuplicate: true, failOnMismatch: true), helper, topology)

    emit:
    gbk = INTEGRONFINDER.out.gbk
}
