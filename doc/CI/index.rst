.. _CI:

Overview
########

:mod:`pyTooling.CI` reads the payloads and files of a continuous integration service into a data model, so a
consumer works with named attributes and typed enumerations instead of nested dictionaries and magic strings.

A model carries no dependency on what is done with it. Converting a pipeline into a software execution trace, a
graph or a report is a consumer of the model, not part of it.

The package itself holds the service-independent structure: pipelines, called workflows, matrices, jobs and steps, and
the dependencies between them. A service's model derives from it, and its exceptions from
:exc:`~pyTooling.CI.CIError`.

The models of the services are packages of their own:

.. list-table::
   :header-rows: 1
   :widths: 25 25 50

   * - Service
     - Package
     - What it reads
   * - GitHub Actions
     - :doc:`pyTooling.GitHub <pyToolGitHub:index>`
     - Workflow runs from GitHub's REST API, workflow files, and actions.
   * - GitLab CI/CD
     - :doc:`pyTooling.GitLab <pyToolGitLab:index>`
     - Pipeline runs from GitLab's REST API, and pipeline files (:file:`.gitlab-ci.yml`).

Both convert a pipeline's run into a trace (:mod:`pyTooling.Tracing`), e.g. to draw it as a Gantt chart.

.. toctree::
   :caption: Models
   :hidden:

   Pipeline

.. seealso::

   :ref:`CI/Pipeline`
      |rarr| The service-independent model of a pipeline and its dependencies.
   :doc:`pyTooling.GitHub <pyToolGitHub:index>`
      |rarr| The models of a GitHub Actions workflow run and workflow file, built on this model.
   :doc:`pyTooling.GitLab <pyToolGitLab:index>`
      |rarr| The models of a GitLab CI/CD pipeline run and pipeline file, built on this model.
